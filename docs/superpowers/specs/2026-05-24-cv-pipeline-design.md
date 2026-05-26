# sl2.0 CV Pipeline — Design Spec
**Date:** 2026-05-24  
**Project:** scout.logi-2.0 (sl2)  
**Status:** Approved — ready for implementation  

---

## Overview

Refactor the monolithic `modal_pipeline/pipeline.py` into a clean modular Python
package at `cv/`. Each module has a single responsibility, communicates through
well-defined data contracts, and is independently testable. The Modal deploy wrapper
stays but imports from `cv/` instead of containing all logic inline.

Target: youth soccer match video → per-player stats, heatmaps, and match summary
JSON. Async overnight processing only. No real-time for Phase 1.

---

## Folder Structure

```
scout.logi-2.0/
├── modal_pipeline/
│   ├── pipeline.py          # Modal wrapper — imports from cv/, stays slim
│   └── requirements.txt
├── cv/
│   ├── __init__.py
│   ├── config.yaml          # All tuneable params (thresholds, model names, paths)
│   ├── main.py              # Orchestrator: loads config, runs full pipeline
│   ├── scene_validator.py   # Histogram + frame-diff: filters replays/crowd shots
│   ├── team_classifier.py   # HSV KMeans n=5: A, B, GK_A, GK_B, REF
│   ├── homography.py        # RANSAC + EMA smoothing + rolling 10-frame LK check
│   ├── ball_tracker.py      # Kalman (x,y,dx,dy) + nearest-neighbour recovery
│   ├── analytics.py         # EMA, velocity zones, sprint debounce, possession
│   ├── exporters.py         # 3 CSVs + match_summary.json + heatmap PNGs
│   └── checkpoint.py        # Frame-level JSON checkpoint every 500 frames → S3
└── tests/
    └── cv/
        ├── fixtures/            # Short annotated clip samples
        ├── test_team_classifier.py
        ├── test_homography.py
        ├── test_ball_tracker.py
        ├── test_analytics.py
        └── test_exporters.py
```

---

## Data Flow

```
video.mp4
    │
    ▼
scene_validator  ──▶ skip non-gameplay frames (replays, crowd, close-ups)
    │
    ▼
homography       ──▶ pitch-to-image H matrix (per frame, residuals stored)
    │
    ▼
YOLOv8x detect   ──▶ bounding boxes: person (class 0), ball (class 32)
    │
    ├──▶ ball_tracker    ──▶ Kalman-smoothed ball (x, y, vx, vy, pts_ts)
    │
    ├──▶ team_classifier ──▶ track_id → team label (A/B/GK_A/GK_B/REF)
    │
    └──▶ ByteTrack       ──▶ player track IDs
              │
              ▼
          analytics  ──▶ per-player: distance, top_speed, velocity_zones,
                         sprint_count, sprint_distance, possession_frames,
                         heatmap_cells; team: compactness, line_height
              │
              ▼
          exporters  ──▶ players.csv, ball.csv, events.csv,
                         match_summary.json, heatmaps/{track_id}.png
              │
              ▼
        checkpoint  ──▶ jobs/{job_id}/checkpoint.json on S3 (every 500 frames)
```

---

## Module Specifications

### `config.yaml`

Single source of truth for all tuneable parameters. Every module reads from this;
nothing is hardcoded.

```yaml
model:
  yolo_weights: yolov8x.pt
  yolo_imgsz: 1280
  batch_size: 8
  stride: 5                    # sample every Nth frame

team_classifier:
  n_clusters: 5                # A, B, GK_A, GK_B, REF
  temporal_vote_frames: 15     # frames before committing a label
  hsv_mask_h_low: 35
  hsv_mask_h_high: 85
  hsv_mask_s_min: 40           # pitch-green exclusion

homography:
  lk_median_threshold_px: 10  # rolling median shift to trigger recompute
  lk_window_frames: 10        # rolling window for LK median
  ema_alpha: 0.15              # matrix smoothing factor
  ransac_reproj_threshold: 5.0

ball_tracker:
  kalman_process_noise: 0.1
  kalman_measurement_noise: 1.0
  max_interpolation_frames: 10
  id_switch_guard_kmh: 42      # discard if implied speed exceeds this

analytics:
  walk_kmh: 7                  # < 7 km/h = walk
  jog_kmh: 14                  # 7–14 = jog
  run_kmh: 21                  # 14–21 = run  (sprint is above sprint_kmh)
  sprint_kmh: 21
  sprint_debounce_frames: 3
  possession_gate_frames: 8
  possession_null_kmh: 30      # ball in flight = null possession
  ema_alpha: 0.35
  pitch_width_m: 68.0
  pitch_length_m: 105.0
  low_confidence_min_frames: 50

checkpoint:
  interval_frames: 500

scene_validator:
  min_green_ratio: 0.25        # frame must be ≥25% pitch green
  max_frame_diff: 0.6          # reject abrupt cuts (replays, crowd shots)
```

---

### `scene_validator.py`

**Input:** frame (numpy array, BGR)  
**Output:** `bool` — `True` if gameplay, `False` if skip

Validates that a frame shows actual match gameplay before expensive inference.

Two checks in order:
1. **Green ratio** — HSV convert, count pixels matching pitch-green range (H:35–85,
   S>40). Reject if < `min_green_ratio` of frame area.
2. **Frame diff** — compare mean absolute difference to previous accepted frame.
   Reject if > `max_frame_diff` (catches replays, close-ups, broadcast cuts).

Returns `True` only if both checks pass. No state beyond the previous accepted frame.

---

### `team_classifier.py`

**Input:** `dict[track_id → crop_list]` — list of BGR image crops per player  
**Output:** `dict[track_id → label]` — label in `{A, B, GK_A, GK_B, REF}`

HSV KMeans n=5 with pitch-green masking and referee colour priors.

Steps:
1. For each crop: convert to HSV, mask out pitch-green pixels (H:35–85, S>40).
2. Compute mean HSV of remaining pixels per crop.
3. Seed KMeans init with referee priors (black, yellow, fluorescent-green HSV centroids).
4. Fit KMeans n=5 on all crop means.
5. Apply 15-frame temporal majority vote before committing any label — prevents
   flickering on partially-occluded frames.
6. Return `track_id → label` mapping.

**Classifier accumulation (Phase 1):** `classify()` must receive crops from
**all active tracks simultaneously**, not one track at a time. In `main.py`,
buffer crops per track across frames. Call `classify()` once per
`temporal_vote_frames` on the full `{track_id: [crops]}` dict. Do NOT call
classify with a single-track dict — KMeans requires comparative samples across
all teams to assign cluster labels meaningfully.

**Key fix vs pipeline.py:** n=2 → n=5. The old classifier merged GK and referee
into the two team clusters, corrupting possession and event attribution.

---

### `homography.py`

**Input:** frame (numpy array, BGR)  
**Output:** `HomographyResult(H: np.ndarray, valid: bool, residual_px: float)`

RANSAC homography from detected pitch-line keypoints to standard pitch coordinates.

Steps:
1. Canny edge detection → Hough lines on green-masked frame.
2. Find line intersections (candidate pitch landmarks). Match them to known
   pitch coordinates by geometric constraints: the boundary rectangle,
   midline, and penalty arc give ~8–12 matchable points. Specifically:
   - Detect the outer boundary rectangle corners (4 pts → pitch corners in m)
   - Detect midline × touchline intersections (2 pts)
   - Collect matched (image_pt, pitch_pt_m) correspondence pairs
3. RANSAC `findHomography(src_pts, dst_pts_m)` on matched correspondence pairs
   (src and dst must be same length N ≥ 4).
4. Apply EMA smoothing to H matrix (`alpha=0.15`).
5. Lucas-Kanade optical flow on detected pitch-line segments — rolling 10-frame
   median shift. If median > `lk_median_threshold_px`, trigger recompute.
6. Store residual (mean reprojection error) in result.

**Matching strategy (Phase 1 — fixed camera):** Detect the largest rectangular
contour in the green-masked frame; its 4 corners are the pitch boundary corners.
Map them to `[(0,0), (68,0), (68,105), (0,105)]` in metres by aspect-ratio
ordering (top-left, top-right, bottom-right, bottom-left). If fewer than 4
corners are detected, return `valid=False`.

**`valid=False`** when residual exceeds threshold or insufficient pitch lines detected.
Invalid frames are excluded from distance and possession calculations and flagged
`homography_valid: false` in CSV output.

**Key fix vs pipeline.py:** single-frame LK trigger → rolling 10-frame median.
Single-frame was too sensitive to tripod vibration; triggered spurious recomputes.

---

### `ball_tracker.py`

**Input:** YOLO detections for class 32 (sports ball) per frame, PTS timestamp  
**Output:** `BallState(x: float, y: float, vx: float, vy: float, pts: float, confidence: float, interpolated: bool)`

Kalman filter on (x, y, dx, dy) state vector.

Steps:
1. On detection: update Kalman, reset interpolation counter.
2. On miss: predict Kalman state. Interpolate up to `max_interpolation_frames`.
   Beyond that: `confidence=0.0`.
3. Velocity check: if frame-to-frame distance implies > `id_switch_guard_kmh`,
   discard the detection (ball can't teleport).
4. Possession null state: if `|v| > possession_null_kmh`, mark `in_flight=True`
   in BallState.

**All timestamps are PTS from ffprobe** — never `frame_idx / fps`.

---

### `analytics.py`

**Input:**
- `tracks: dict[track_id → list[PlayerFrame]]` — per-frame position + team label

  ```python
  @dataclass
  class PlayerFrame:
      track_id: int
      team: str           # A / B / GK_A / GK_B / REF
      pts: float          # ffprobe presentation timestamp
      img_x: float        # bounding box centre, image coords
      img_y: float
      pitch_x: float      # projected to pitch coords (NaN if homography invalid)
      pitch_y: float
      homography_valid: bool
  ```

- `ball_states: list[BallState]` — Kalman-smoothed ball (one per processed frame)
- `homography_results: list[HomographyResult]` — per-frame H matrix + validity
- `config: AnalyticsConfig`

**Output:** `MatchStats` dataclass:
```python
@dataclass
class PlayerStats:
    track_id: int
    team: str
    distance_m: float
    top_speed_kmh: float
    velocity_zones: dict[str, float]  # walk/jog/run/sprint seconds
    sprint_count: int
    sprint_distance_m: float
    possession_frames: int
    heatmap: np.ndarray               # 2D grid of pitch positions
    low_confidence: bool

@dataclass
class MatchStats:
    players: dict[int, PlayerStats]
    team_possession: dict[str, float]  # A/B percentage
    team_compactness: dict[str, list[float]]  # per-frame
    defensive_line_height: dict[str, list[float]]
    total_frames_tracked: int
    low_confidence_players: list[int]
```

**Sprint detection:** 3 consecutive frames > `sprint_kmh`. EMA-smoothed positions
(α=0.35) before velocity calculation to reduce noise.

**Possession transfer gate:** 8 consecutive frames of sustained control before
possession transfers. Ball in-flight (`in_flight=True`) = null possession.

**Distance calculation:** uses homography-projected pitch coordinates when
`homography_valid=True`. Falls back to image-coordinate normalisation
(`img_cx / frame_w * pitch_width_m`) on invalid frames — flagged in output.

**Low confidence:** any player with < `low_confidence_min_frames` tracked frames
gets `low_confidence=True`. Dashboard must grey these out.

---

### `exporters.py`

**Input:** `MatchStats`, output directory path  
**Output:** files written to disk / S3

Produces:
1. **`players.csv`** — one row per player per frame: `track_id, team, pts, pitch_x, pitch_y, speed_kmh, in_possession, low_confidence, homography_valid`
2. **`ball.csv`** — one row per frame: `pts, pitch_x, pitch_y, speed_kmh, in_flight, interpolated, confidence`
3. **`events.csv`** — sprint events: `track_id, team, start_pts, end_pts, distance_m, peak_speed_kmh`
4. **`match_summary.json`** — aggregate stats per player + team possession + confidence flags
5. **`heatmaps/{track_id}.png`** — 2D kernel density on pitch grid, one per player

All metrics below `low_confidence_min_frames` threshold are included in CSV with
`low_confidence=true` column. Dashboard decides what to display — exporters never
suppress data.

---

### `checkpoint.py`

**Input:** frame index, partial `MatchStats`, S3 config  
**Output:** `jobs/{job_id}/checkpoint.json` written to S3

Serialises current pipeline state every `interval_frames` frames. On spot-instance
eviction, the pipeline resumes from the last checkpoint rather than restarting.

Checkpoint schema:
```json
{
  "frame_idx": 12500,
  "pts_offset": 498.2,
  "tracks": { "...": "..." },
  "ball_states": [ "..." ],
  "team_assignments": { "...": "..." },
  "partial_stats": { "...": "..." },
  "checkpoint_ts": "2026-05-24T22:00:00Z"
}
```

On resume: `main.py` checks for an existing checkpoint before processing. If found,
loads state and seeks the video to `frame_idx` before continuing.

---

### `main.py`

**Input:** `job_id`, `video_s3_key`, `results_bucket`, `config_path`  
**Output:** results written to S3, status updated via meta.json

Orchestrates the full pipeline:

```
1. Load config.yaml
2. Check S3 for existing checkpoint → resume or start fresh
3. Download video from S3
4. Open video with OpenCV, iterate frames (stride=config.stride)
5. Accumulate frames into batches of `batch_size` before inference:
   a. scene_validator → filter non-gameplay frames from batch
   b. homography → H matrix + residual per frame
   c. YOLOv8x batch inference → detections for all frames in batch
   d. ByteTrack → track IDs per frame
   e. ball_tracker → BallState per frame
   f. team_classifier → label assignment (accumulate crops, temporal vote)
   g. analytics.update(batch_frame_data)
   h. checkpoint.maybe_save(frame_idx, partial_stats)
6. analytics.finalise() → MatchStats
7. exporters.write(match_stats, output_dir)
8. Upload results to S3
9. Update meta.json: status=done, progress=100
```

**PTS anchor:** `ffprobe` extracts presentation timestamps before processing starts.
Frame iterator yields `(frame, pts)` pairs — no timestamp is ever calculated from
frame index.

---

## Technical Decisions

| Decision | Choice | Reason |
|----------|--------|--------|
| Timestamps | ffprobe PTS (not frame_idx/fps) | VFR youth footage drifts 30s+ over 90 min with static fps |
| Team clusters | n=5 (A, B, GK_A, GK_B, REF) | n=2 merges GKs/refs into team clusters, corrupts possession |
| Team features | HSV KMeans | Faster, cheaper, interpretable; SigLIP available as fallback |
| Homography trigger | Rolling 10-frame LK median | Single-frame too noisy on handheld/tripod footage |
| Orchestration | Modal (Phase 1) | Already proven; EKS migration at Phase 2 when volume justifies it |
| Config | Single config.yaml | All thresholds tuneable without code changes |

---

## Build Order

Build bottom-up — each module tested before the next depends on it:

1. `checkpoint.py` — pure S3 I/O, no CV deps
2. `team_classifier.py` — pure image crops → labels, no tracking deps
3. `ball_tracker.py` — pure detections → Kalman state
4. `analytics.py` — takes tracker output, pure math
5. `homography.py` — pitch lines → H matrix
6. `exporters.py` — stats → files
7. `scene_validator.py` — frame → bool
8. `main.py` — wires all modules together
9. `modal_pipeline/pipeline.py` — slim wrapper imports `cv.main`

Each module gets unit tests before the next one starts. No module is considered
done until its tests pass.

---

## Testing Strategy

**Unit tests** (`tests/cv/`): each module tested in isolation with fixture data.

| Module | Test approach |
|--------|--------------|
| `team_classifier` | Fixture crops with known team colours; assert label assignment |
| `ball_tracker` | Synthetic detection sequences with gaps; assert Kalman continuity |
| `analytics` | Known track sequences; assert distance/sprint/possession calculations |
| `homography` | Synthetic pitch-line frames; assert H matrix validity + residual |
| `exporters` | Known MatchStats; assert CSV schema + JSON structure |
| `checkpoint` | Round-trip: serialise → deserialise, assert state equality |

**Golden match suite** (Phase 1, before beta clubs): 3 annotated match clips covering
worst-case conditions (harsh sun, floodlights, multi-sport field markings). `validate.py`
runs the full pipeline against ground-truth annotations and asserts output within
tolerance. This gates any model change before it reaches production.

---

## What This Is Not

- No real-time processing (Phase 1 is async overnight only)
- No T-DEED action spotting (Phase 2)
- No LLM coaching engine (Phase 2)
- No COPPA obfuscation worker (separate spec)
- No EKS/Karpenter (Phase 2)
- No React Native (Phase 2)
