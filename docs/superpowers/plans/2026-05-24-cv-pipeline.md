# sl2.0 CV Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers-extended-cc:subagent-driven-development (recommended) or superpowers-extended-cc:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a modular Python CV pipeline at `cv/` inside scout.logi-2.0 that processes youth soccer match video and produces per-player stats, heatmaps, and a match summary JSON.

**Architecture:** Eight focused modules (checkpoint, team_classifier, ball_tracker, analytics, homography, exporters, scene_validator, main) built bottom-up with TDD. The existing Modal wrapper in `modal_pipeline/pipeline.py` is slimmed down to import from `cv.main`. All thresholds live in `cv/config.yaml`.

**Tech Stack:** Python 3.12, ultralytics (YOLOv8x), supervision (ByteTrack), opencv-python-headless, scikit-learn (KMeans), numpy, scipy, pandas, matplotlib, boto3, PyYAML, pytest.

**Spec:** `docs/superpowers/specs/2026-05-24-cv-pipeline-design.md`

---

## Task 0: Project Setup

**Goal:** Create the `cv/` package skeleton, shared types, `config.yaml`, and pytest configuration so every subsequent module has a consistent foundation to import from.

**Files:**
- Create: `cv/__init__.py`
- Create: `cv/types.py`
- Create: `cv/config.yaml`
- Create: `requirements-cv.txt`
- Create: `requirements-cv-dev.txt`
- Create: `tests/__init__.py`
- Create: `tests/cv/__init__.py`
- Create: `tests/cv/fixtures/__init__.py`
- Create: `pytest.ini`

**Acceptance Criteria:**
- [ ] `python -c "from cv.types import BallState, HomographyResult, PlayerFrame, PlayerStats, MatchStats"` exits 0
- [ ] `python -c "import cv; import yaml; yaml.safe_load(open('cv/config.yaml'))"` exits 0
- [ ] `pytest tests/cv/ -v` collects 0 tests and exits 0 (no errors, just empty)

**Verify:** `pytest tests/cv/ -v` → `0 passed`

**Steps:**

- [ ] **Step 1: Create `cv/__init__.py`**

```python
# cv/__init__.py
"""sl2.0 CV pipeline — modular soccer video analysis."""
```

- [ ] **Step 2: Create `cv/types.py` with all shared dataclasses**

```python
# cv/types.py
"""Shared dataclasses used across all cv/ modules."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
import numpy as np


@dataclass
class BallState:
    x: float                # pitch coords (m) if homography valid, else image px
    y: float
    vx: float               # velocity in same units per frame
    vy: float
    pts: float              # ffprobe presentation timestamp (seconds)
    confidence: float       # 0.0–1.0; 0.0 when beyond interpolation window
    interpolated: bool      # True when Kalman-predicted, no detection this frame
    in_flight: bool         # True when |v| > possession_null_kmh


@dataclass
class HomographyResult:
    H: Optional[np.ndarray]  # 3×3 homography matrix; None when invalid
    valid: bool
    residual_px: float        # mean reprojection error in pixels


@dataclass
class PlayerFrame:
    track_id: int
    team: str               # 'A' | 'B' | 'GK_A' | 'GK_B' | 'REF'
    pts: float
    img_x: float            # bounding-box centre, image coords (px)
    img_y: float
    pitch_x: float          # projected to pitch coords (m); float('nan') if invalid
    pitch_y: float
    homography_valid: bool


@dataclass
class PlayerStats:
    track_id: int
    team: str
    distance_m: float
    top_speed_kmh: float
    velocity_zones: dict    # {'walk': s, 'jog': s, 'run': s, 'sprint': s}
    sprint_count: int
    sprint_distance_m: float
    possession_frames: int
    heatmap: np.ndarray     # 2-D grid; shape (grid_h, grid_w)
    low_confidence: bool


@dataclass
class MatchStats:
    players: dict           # {track_id: PlayerStats}
    team_possession: dict   # {'A': 0.62, 'B': 0.38}
    team_compactness: dict  # {'A': [float, …], 'B': [float, …]}
    defensive_line_height: dict  # {'A': [float, …], 'B': [float, …]}
    total_frames_tracked: int
    low_confidence_players: list  # [track_id, …]
```

- [ ] **Step 3: Create `cv/config.yaml`**

```yaml
# cv/config.yaml — all tuneable parameters for the sl2 CV pipeline
model:
  yolo_weights: yolov8x.pt
  yolo_imgsz: 1280
  batch_size: 8
  stride: 5              # process every Nth frame

team_classifier:
  n_clusters: 5          # A, B, GK_A, GK_B, REF
  temporal_vote_frames: 15
  hsv_mask_h_low: 35
  hsv_mask_h_high: 85
  hsv_mask_s_min: 40     # pitch-green exclusion

homography:
  lk_median_threshold_px: 10.0
  lk_window_frames: 10
  ema_alpha: 0.15
  ransac_reproj_threshold: 5.0
  residual_reject_px: 20.0   # flag frame as invalid above this residual

ball_tracker:
  kalman_process_noise: 0.1
  kalman_measurement_noise: 1.0
  max_interpolation_frames: 10
  id_switch_guard_kmh: 42.0

analytics:
  sprint_kmh: 21.0
  sprint_debounce_frames: 3
  possession_gate_frames: 8
  possession_null_kmh: 30.0
  ema_alpha: 0.35
  pitch_width_m: 68.0
  pitch_length_m: 105.0
  low_confidence_min_frames: 50
  heatmap_grid_w: 52
  heatmap_grid_h: 34
  fps_assumed: 25.0      # used only for km/h conversion; actual timing uses PTS

checkpoint:
  interval_frames: 500

scene_validator:
  min_green_ratio: 0.25
  max_frame_diff: 0.6
```

- [ ] **Step 4: Create `requirements-cv.txt`**

```
ultralytics>=8.3
supervision>=0.25
boto3>=1.34
torch
torchvision
scikit-learn>=1.4
opencv-python-headless>=4.9
numpy>=1.26
scipy>=1.12.0
pandas>=2.2.0
matplotlib>=3.8.0
PyYAML>=6.0
Pillow>=10.0
```

- [ ] **Step 5: Create `requirements-cv-dev.txt`**

```
-r requirements-cv.txt
pytest>=8.0
pytest-cov>=4.0
```

- [ ] **Step 6: Create `pytest.ini`**

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short
```

- [ ] **Step 7: Create empty `__init__.py` files**

```bash
touch tests/__init__.py tests/cv/__init__.py tests/cv/fixtures/__init__.py
```

- [ ] **Step 8: Verify setup**

```bash
cd /Users/dee/scout.logi-2.0
python -c "from cv.types import BallState, HomographyResult, PlayerFrame, MatchStats; print('types OK')"
python -c "import yaml; c = yaml.safe_load(open('cv/config.yaml')); print('config OK:', list(c.keys()))"
pytest tests/cv/ -v
```

Expected:
```
types OK
config OK: ['model', 'team_classifier', 'homography', 'ball_tracker', 'analytics', 'checkpoint', 'scene_validator']
0 passed
```

- [ ] **Step 9: Commit**

```bash
git add cv/ tests/ requirements-cv.txt requirements-cv-dev.txt pytest.ini
git commit -m "feat: scaffold cv/ package — types, config, test structure"
```

---

## Task 1: checkpoint.py

**Goal:** Implement S3 checkpoint save/load so the pipeline can resume after a spot-instance eviction without reprocessing from frame 0.

**Files:**
- Create: `cv/checkpoint.py`
- Create: `tests/cv/test_checkpoint.py`

**Acceptance Criteria:**
- [ ] `save()` writes `jobs/{job_id}/checkpoint.json` to the correct S3 bucket with `frame_idx`, `pts_offset`, and all state keys present
- [ ] `load()` returns `None` when no checkpoint exists
- [ ] `load()` returns the full state dict when a checkpoint exists
- [ ] `should_checkpoint(500, 500)` returns `True`; `should_checkpoint(0, 500)` and `should_checkpoint(499, 500)` return `False`
- [ ] Round-trip: save then load returns identical data

**Verify:** `pytest tests/cv/test_checkpoint.py -v` → `5 passed`

**Steps:**

- [ ] **Step 1: Write the failing tests first**

```python
# tests/cv/test_checkpoint.py
import json
import pytest
from io import BytesIO
from unittest.mock import MagicMock
from cv import checkpoint


def _mock_s3(data=None):
    """Return a mock boto3 S3 client."""
    mock = MagicMock()
    if data is not None:
        mock.get_object.return_value = {
            'Body': BytesIO(json.dumps(data).encode())
        }
    else:
        err_cls = type('NoSuchKey', (Exception,), {})
        mock.exceptions.NoSuchKey = err_cls
        mock.get_object.side_effect = err_cls('not found')
    return mock


def test_save_writes_correct_s3_key():
    s3 = MagicMock()
    state = {'tracks': {'1': [{'x': 10.0}]}, 'team_assignments': {'1': 'A'}}
    checkpoint.save('job123', 500, 20.0, state, 'my-bucket', s3_client=s3)
    call_kwargs = s3.put_object.call_args.kwargs
    assert call_kwargs['Key'] == 'jobs/job123/checkpoint.json'
    assert call_kwargs['Bucket'] == 'my-bucket'
    body = json.loads(call_kwargs['Body'])
    assert body['frame_idx'] == 500
    assert body['pts_offset'] == 20.0
    assert body['tracks'] == state['tracks']
    assert body['team_assignments'] == state['team_assignments']
    assert 'checkpoint_ts' in body


def test_load_returns_none_when_missing():
    s3 = _mock_s3(data=None)
    assert checkpoint.load('job999', 'bucket', s3_client=s3) is None


def test_load_returns_state_when_present():
    data = {'frame_idx': 1000, 'pts_offset': 40.0, 'tracks': {}, 'team_assignments': {}}
    s3 = _mock_s3(data=data)
    result = checkpoint.load('job123', 'bucket', s3_client=s3)
    assert result['frame_idx'] == 1000
    assert result['pts_offset'] == 40.0


def test_should_checkpoint_at_interval():
    assert checkpoint.should_checkpoint(500, 500) is True
    assert checkpoint.should_checkpoint(1000, 500) is True
    assert checkpoint.should_checkpoint(499, 500) is False
    assert checkpoint.should_checkpoint(0, 500) is False


def test_roundtrip():
    state = {
        'tracks': {'7': [{'img_x': 100.0, 'pts': 3.2}]},
        'team_assignments': {'7': 'B'},
        'ball_states': [{'x': 50.0, 'y': 30.0}],
    }
    saved_body = {}

    def capture_put(**kwargs):
        saved_body['data'] = json.loads(kwargs['Body'])

    s3_save = MagicMock()
    s3_save.put_object.side_effect = lambda **kw: capture_put(**kw)
    checkpoint.save('jobX', 250, 10.0, state, 'bkt', s3_client=s3_save)

    s3_load = MagicMock()
    s3_load.get_object.return_value = {'Body': BytesIO(json.dumps(saved_body['data']).encode())}
    result = checkpoint.load('jobX', 'bkt', s3_client=s3_load)

    assert result['tracks'] == state['tracks']
    assert result['team_assignments'] == state['team_assignments']
    assert result['frame_idx'] == 250
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_checkpoint.py -v
```

Expected: `ImportError: cannot import name 'checkpoint' from 'cv'`

- [ ] **Step 3: Implement `cv/checkpoint.py`**

```python
# cv/checkpoint.py
"""Spot-instance checkpoint: serialise pipeline state to S3 every N frames."""
import json
import boto3
from datetime import datetime, timezone
from typing import Any


def save(
    job_id: str,
    frame_idx: int,
    pts_offset: float,
    state: dict,
    bucket: str,
    s3_client=None,
) -> None:
    """Serialise pipeline state and upload to S3."""
    if s3_client is None:
        s3_client = boto3.client('s3')
    payload = {
        'frame_idx': frame_idx,
        'pts_offset': pts_offset,
        'checkpoint_ts': datetime.now(timezone.utc).isoformat(),
        **state,
    }
    s3_client.put_object(
        Bucket=bucket,
        Key=f'jobs/{job_id}/checkpoint.json',
        Body=json.dumps(payload),
        ContentType='application/json',
    )


def load(job_id: str, bucket: str, s3_client=None) -> dict | None:
    """Download and deserialise checkpoint. Returns None if not found."""
    if s3_client is None:
        s3_client = boto3.client('s3')
    try:
        resp = s3_client.get_object(Bucket=bucket, Key=f'jobs/{job_id}/checkpoint.json')
        return json.loads(resp['Body'].read())
    except Exception:
        return None


def should_checkpoint(frame_idx: int, interval: int) -> bool:
    """True when frame_idx is a non-zero multiple of interval."""
    return frame_idx > 0 and frame_idx % interval == 0
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_checkpoint.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/checkpoint.py tests/cv/test_checkpoint.py
git commit -m "feat(cv): implement checkpoint.py — S3 save/load + interval check"
```

---

## Task 2: team_classifier.py

**Goal:** Classify each tracked player into one of `{A, B, GK_A, GK_B, REF}` using HSV KMeans n=5 with pitch-green masking and referee colour priors.

**Files:**
- Create: `cv/team_classifier.py`
- Create: `tests/cv/test_team_classifier.py`

**Acceptance Criteria:**
- [ ] Given crops of two clearly different colours (red and blue), `classify()` assigns all red crops to one label and all blue crops to another
- [ ] Pitch-green pixels (H:35–85, S>40) are excluded from HSV means
- [ ] `classify()` returns `'A'` for all tracks when fewer than `n_clusters` tracks are provided
- [ ] Output keys match input `track_id` keys exactly

**Verify:** `pytest tests/cv/test_team_classifier.py -v` → `4 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_team_classifier.py
import numpy as np
import pytest
from cv import team_classifier


def _solid_bgr_crop(b, g, r, size=20):
    """Return a solid-colour BGR crop."""
    crop = np.zeros((size, size, 3), dtype=np.uint8)
    crop[:, :] = [b, g, r]
    return crop


def _green_crop(size=20):
    """Pure pitch-green crop — should be masked out."""
    # HSV H≈60 (green), S=255, V=200 → BGR≈[0, 200, 0]
    crop = np.zeros((size, size, 3), dtype=np.uint8)
    crop[:, :] = [0, 200, 0]
    return crop


def test_two_colour_groups_separated():
    """Red crops and blue crops should land in different clusters."""
    red = _solid_bgr_crop(0, 0, 200)
    blue = _solid_bgr_crop(200, 0, 0)
    crops = {
        1: [red] * 5,
        2: [red] * 5,
        3: [blue] * 5,
        4: [blue] * 5,
        5: [blue] * 5,
    }
    result = team_classifier.classify(crops)
    # Tracks 1,2 should share a label; tracks 3,4,5 should share a different label
    assert result[1] == result[2]
    assert result[3] == result[4] == result[5]
    assert result[1] != result[3]


def test_returns_all_keys():
    red = _solid_bgr_crop(0, 0, 200)
    blue = _solid_bgr_crop(200, 0, 0)
    crops = {10: [red] * 5, 20: [blue] * 5, 30: [red] * 5,
             40: [blue] * 5, 50: [red] * 5}
    result = team_classifier.classify(crops)
    assert set(result.keys()) == {10, 20, 30, 40, 50}


def test_fallback_when_too_few_tracks():
    """Fewer tracks than n_clusters → all labelled 'A'."""
    red = _solid_bgr_crop(0, 0, 200)
    crops = {1: [red] * 3, 2: [red] * 3}
    result = team_classifier.classify(crops)
    assert all(v == 'A' for v in result.values())


def test_green_pixels_masked():
    """A crop that is entirely pitch-green should not crash and should be skipped."""
    green = _green_crop()
    red = _solid_bgr_crop(0, 0, 200)
    # 4 red tracks + 1 green-only (will have no valid HSV mean)
    crops = {1: [red]*5, 2: [red]*5, 3: [red]*5, 4: [red]*5, 5: [green]*5}
    # Should not raise; track 5 gets default label
    result = team_classifier.classify(crops)
    assert 5 in result
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_team_classifier.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/team_classifier.py`**

```python
# cv/team_classifier.py
"""HSV KMeans n=5 team classification with pitch-green masking."""
import cv2
import numpy as np
from sklearn.cluster import KMeans
from typing import Dict, List, Optional

LABELS = ['A', 'B', 'GK_A', 'GK_B', 'REF']

# Referee HSV priors: black, yellow, fluorescent-green
_REF_PRIORS = np.array([
    [0,   0,  20],   # black
    [30, 255, 220],  # yellow
    [75, 200, 200],  # fluorescent green
], dtype=np.float32)


def _mean_hsv(crop: np.ndarray, h_low=35, h_high=85, s_min=40) -> Optional[np.ndarray]:
    """Return mean HSV of non-pitch-green pixels; None if fewer than 10 remain."""
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s = hsv[:, :, 0], hsv[:, :, 1]
    pitch = (h >= h_low) & (h <= h_high) & (s > s_min)
    valid = hsv[~pitch]
    if len(valid) < 10:
        return None
    return valid.mean(axis=0)


def classify(
    crops_by_id: Dict[int, List[np.ndarray]],
    n_clusters: int = 5,
) -> Dict[int, str]:
    """
    Classify each track_id into {A, B, GK_A, GK_B, REF}.

    crops_by_id: accumulated BGR crops over the last temporal_vote_frames.
    Returns:    {track_id: label_string}
    """
    track_ids = list(crops_by_id.keys())
    means, valid_ids = [], []

    for tid in track_ids:
        hsv_list = [_mean_hsv(c) for c in crops_by_id[tid] if c is not None]
        hsv_list = [m for m in hsv_list if m is not None]
        if hsv_list:
            means.append(np.mean(hsv_list, axis=0))
            valid_ids.append(tid)

    if len(valid_ids) < n_clusters:
        return {tid: 'A' for tid in track_ids}

    X = np.array(means, dtype=np.float32)

    # Build KMeans init: referee priors + data-sampled centres
    n_ref = min(len(_REF_PRIORS), n_clusters - 2)
    n_data = n_clusters - n_ref
    rng = np.random.default_rng(42)
    data_idx = rng.choice(len(X), size=n_data, replace=False)
    init_centers = np.vstack([_REF_PRIORS[:n_ref], X[data_idx]])

    km = KMeans(n_clusters=n_clusters, init=init_centers, n_init=1, random_state=42)
    cluster_labels = km.fit_predict(X)

    result = {tid: LABELS[cluster_labels[i]] for i, tid in enumerate(valid_ids)}
    # Tracks with no valid HSV mean fall back to 'A'
    for tid in track_ids:
        result.setdefault(tid, 'A')
    return result
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_team_classifier.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/team_classifier.py tests/cv/test_team_classifier.py
git commit -m "feat(cv): implement team_classifier.py — HSV KMeans n=5 with referee priors"
```

---

## Task 3: ball_tracker.py

**Goal:** Track the ball across frames using a Kalman filter (constant-velocity model), with interpolation on missed detections, velocity guard against teleportation, and possession null-state flagging.

**Files:**
- Create: `cv/ball_tracker.py`
- Create: `tests/cv/test_ball_tracker.py`

**Acceptance Criteria:**
- [ ] Initialise on first detection; subsequent predictions stay smooth
- [ ] Missed detections up to `max_interpolation_frames` return `interpolated=True` with `confidence>0`
- [ ] Missed detections beyond the window return `confidence=0.0`
- [ ] A detection implying speed > `id_switch_guard_kmh` is rejected (treated as missed)
- [ ] Ball velocity > `possession_null_kmh` sets `in_flight=True`

**Verify:** `pytest tests/cv/test_ball_tracker.py -v` → `5 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_ball_tracker.py
import pytest
from cv.ball_tracker import BallTracker


CFG = {
    'kalman_process_noise': 0.1,
    'kalman_measurement_noise': 1.0,
    'max_interpolation_frames': 5,
    'id_switch_guard_kmh': 42.0,
    'possession_null_kmh': 30.0,
    'fps_assumed': 25.0,
}


def test_initialise_on_first_detection():
    tracker = BallTracker(CFG)
    state = tracker.update(x=100.0, y=50.0, pts=0.04, detected=True)
    assert abs(state.x - 100.0) < 1.0
    assert abs(state.y - 50.0) < 1.0
    assert not state.interpolated
    assert state.confidence > 0


def test_interpolation_within_window():
    tracker = BallTracker(CFG)
    tracker.update(x=100.0, y=50.0, pts=0.0, detected=True)
    state = tracker.update(x=0, y=0, pts=0.04, detected=False)
    assert state.interpolated is True
    assert state.confidence > 0


def test_confidence_zero_beyond_window():
    tracker = BallTracker(CFG)
    tracker.update(x=100.0, y=50.0, pts=0.0, detected=True)
    state = None
    for i in range(CFG['max_interpolation_frames'] + 2):
        state = tracker.update(x=0, y=0, pts=(i+1)*0.04, detected=False)
    assert state.confidence == 0.0


def test_teleport_detection_rejected():
    """Detection implying >42 km/h from last position is ignored."""
    tracker = BallTracker(CFG)
    tracker.update(x=0.0, y=0.0, pts=0.0, detected=True)
    # 42 km/h = 11.67 m/s; at 25fps that's ~0.47 m/frame
    # Place ball 100m away in one frame — clearly a teleport
    state = tracker.update(x=100.0, y=0.0, pts=0.04, detected=True)
    assert state.interpolated is True  # teleport rejected → treated as miss


def test_in_flight_when_fast():
    """Ball moving faster than possession_null_kmh sets in_flight=True."""
    tracker = BallTracker(CFG)
    # Give it two detections far apart to build up velocity
    tracker.update(x=0.0, y=0.0, pts=0.0, detected=True)
    # 30 km/h = 8.33 m/s; at 25fps = 0.33 m/frame
    state = tracker.update(x=0.5, y=0.0, pts=0.04, detected=True)
    # velocity should exceed 30 km/h → in_flight
    assert state.in_flight is True
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_ball_tracker.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/ball_tracker.py`**

```python
# cv/ball_tracker.py
"""Kalman-filter ball tracker with interpolation and velocity guards."""
import math
import numpy as np
from cv.types import BallState


class BallTracker:
    """
    Constant-velocity Kalman filter on (x, y).
    State vector: [x, y, vx, vy]
    """

    def __init__(self, cfg: dict):
        self._pn = cfg['kalman_process_noise']
        self._mn = cfg['kalman_measurement_noise']
        self._max_interp = cfg['max_interpolation_frames']
        self._guard_kmh = cfg['id_switch_guard_kmh']
        self._null_kmh = cfg['possession_null_kmh']
        self._fps = cfg.get('fps_assumed', 25.0)

        dt = 1.0
        self._F = np.array([[1, 0, dt, 0],
                             [0, 1, 0, dt],
                             [0, 0, 1,  0],
                             [0, 0, 0,  1]], dtype=float)
        self._H = np.array([[1, 0, 0, 0],
                             [0, 1, 0, 0]], dtype=float)
        self._Q = np.eye(4) * self._pn
        self._R = np.eye(2) * self._mn
        self._x: np.ndarray | None = None
        self._P = np.eye(4) * 10.0
        self._miss_count = 0
        self._last_pts: float | None = None

    # ------------------------------------------------------------------ #
    def update(
        self,
        x: float,
        y: float,
        pts: float,
        detected: bool,
    ) -> BallState:
        """
        Call once per processed frame.
        If detected=False, x/y are ignored (Kalman predict only).
        """
        if self._x is None:
            # Initialise on first detection
            if not detected:
                return BallState(x=0, y=0, vx=0, vy=0, pts=pts,
                                 confidence=0.0, interpolated=True, in_flight=False)
            self._x = np.array([x, y, 0.0, 0.0])
            self._P = np.eye(4) * 10.0
            self._last_pts = pts
            self._miss_count = 0
            speed = 0.0
            return BallState(x=x, y=y, vx=0, vy=0, pts=pts,
                             confidence=1.0, interpolated=False,
                             in_flight=speed > self._null_kmh)

        # Predict
        self._x = self._F @ self._x
        self._P = self._F @ self._P @ self._F.T + self._Q

        if detected:
            # Velocity guard: reject detection if implied speed > guard_kmh
            pred_x, pred_y = self._x[0], self._x[1]
            dist_m = math.hypot(x - pred_x, y - pred_y)
            speed_kmh = dist_m * self._fps * 3.6
            if speed_kmh > self._guard_kmh:
                detected = False  # treat as a miss

        if detected:
            z = np.array([x, y])
            S = self._H @ self._P @ self._H.T + self._R
            K = self._P @ self._H.T @ np.linalg.inv(S)
            self._x = self._x + K @ (z - self._H @ self._x)
            self._P = (np.eye(4) - K @ self._H) @ self._P
            self._miss_count = 0
            confidence = 1.0
            interpolated = False
        else:
            self._miss_count += 1
            if self._miss_count > self._max_interp:
                confidence = 0.0
            else:
                confidence = max(0.0, 1.0 - self._miss_count / self._max_interp)
            interpolated = True

        vx, vy = self._x[2], self._x[3]
        speed_ms = math.hypot(vx, vy) * self._fps
        speed_kmh = speed_ms * 3.6
        self._last_pts = pts

        return BallState(
            x=float(self._x[0]),
            y=float(self._x[1]),
            vx=float(vx),
            vy=float(vy),
            pts=pts,
            confidence=confidence,
            interpolated=interpolated,
            in_flight=speed_kmh > self._null_kmh,
        )
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_ball_tracker.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/ball_tracker.py tests/cv/test_ball_tracker.py
git commit -m "feat(cv): implement ball_tracker.py — Kalman filter with velocity guards"
```

---

## Task 4: analytics.py

**Goal:** Compute per-player distance, speed zones, sprint detection, possession, and heatmap from a sequence of `PlayerFrame` and `BallState` objects.

**Files:**
- Create: `cv/analytics.py`
- Create: `tests/cv/test_analytics.py`

**Acceptance Criteria:**
- [ ] Player covering 10 m across 10 frames reports `distance_m ≈ 10.0`
- [ ] 3 consecutive frames above sprint threshold registers exactly 1 sprint
- [ ] 2 consecutive frames above sprint threshold registers 0 sprints (debounce)
- [ ] Player with `total_frames_tracked < low_confidence_min_frames` has `low_confidence=True`
- [ ] Possession gate: 8 consecutive frames near ball → counted; 7 → not counted as transfer

**Verify:** `pytest tests/cv/test_analytics.py -v` → `5 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_analytics.py
import math
import pytest
from cv.types import PlayerFrame, BallState
from cv.analytics import AnalyticsEngine


CFG = {
    'sprint_kmh': 21.0,
    'sprint_debounce_frames': 3,
    'possession_gate_frames': 8,
    'possession_null_kmh': 30.0,
    'ema_alpha': 0.35,
    'pitch_width_m': 68.0,
    'pitch_length_m': 105.0,
    'low_confidence_min_frames': 50,
    'heatmap_grid_w': 52,
    'heatmap_grid_h': 34,
    'fps_assumed': 25.0,
}

_DT = 1.0 / 25.0  # one frame duration at 25fps


def _pf(track_id, team, pitch_x, pitch_y, pts, hv=True):
    return PlayerFrame(
        track_id=track_id, team=team, pts=pts,
        img_x=0, img_y=0,
        pitch_x=pitch_x, pitch_y=pitch_y,
        homography_valid=hv,
    )


def _bs(pts, speed_kmh=0.0, in_flight=False):
    vx = speed_kmh / 3.6 / 25.0
    return BallState(x=0, y=0, vx=vx, vy=0, pts=pts,
                     confidence=1.0, interpolated=False, in_flight=in_flight)


def test_distance_calculation():
    """Player moves 1 m/frame for 10 frames → distance ≈ 10 m."""
    eng = AnalyticsEngine(CFG)
    for i in range(10):
        frame = [_pf(1, 'A', float(i), 0.0, i * _DT)]
        ball = [_bs(i * _DT)]
        eng.update(frame, ball)
    stats = eng.finalise()
    assert abs(stats.players[1].distance_m - 9.0) < 0.5  # 9 intervals between 10 pts


def test_sprint_requires_debounce():
    """Exactly 3 consecutive fast frames → 1 sprint. 2 → 0 sprints."""
    # sprint_kmh=21; at 25fps, 21/3.6/25 = 0.233 m/frame
    fast_dist = 21.0 / 3.6 / 25.0 + 0.1  # slightly above threshold

    eng2 = AnalyticsEngine(CFG)
    for i in range(2):
        eng2.update([_pf(1, 'A', i * fast_dist, 0, i * _DT)], [_bs(i * _DT)])
    s2 = eng2.finalise()
    assert s2.players[1].sprint_count == 0

    eng3 = AnalyticsEngine(CFG)
    for i in range(3):
        eng3.update([_pf(1, 'A', i * fast_dist, 0, i * _DT)], [_bs(i * _DT)])
    s3 = eng3.finalise()
    assert s3.players[1].sprint_count == 1


def test_low_confidence_flag():
    eng = AnalyticsEngine(CFG)
    # Only 10 frames — below min_frames threshold of 50
    for i in range(10):
        eng.update([_pf(1, 'A', float(i), 0, i * _DT)], [_bs(i * _DT)])
    stats = eng.finalise()
    assert stats.players[1].low_confidence is True


def test_high_confidence_flag():
    eng = AnalyticsEngine(CFG)
    for i in range(60):
        eng.update([_pf(1, 'A', float(i % 68), 0, i * _DT)], [_bs(i * _DT)])
    stats = eng.finalise()
    assert stats.players[1].low_confidence is False


def test_possession_null_when_ball_in_flight():
    eng = AnalyticsEngine(CFG)
    # 10 frames near ball but ball is in flight → no possession counted
    for i in range(10):
        ball = _bs(i * _DT, speed_kmh=35.0, in_flight=True)
        eng.update([_pf(1, 'A', 0.0, 0.0, i * _DT)], [ball])
    stats = eng.finalise()
    assert stats.players[1].possession_frames == 0
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_analytics.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/analytics.py`**

```python
# cv/analytics.py
"""Per-player statistics: distance, speed zones, sprints, possession, heatmap."""
import math
import numpy as np
from collections import defaultdict
from cv.types import PlayerFrame, BallState, PlayerStats, MatchStats


class AnalyticsEngine:
    """
    Accumulates per-frame data and computes MatchStats on finalise().
    Call update() once per batch of frames in PTS order.
    """

    def __init__(self, cfg: dict):
        self._cfg = cfg
        self._fps = cfg['fps_assumed']
        self._sprint_ms = cfg['sprint_kmh'] / 3.6
        self._sprint_db = cfg['sprint_debounce_frames']
        self._poss_gate = cfg['possession_gate_frames']
        self._null_kmh = cfg['possession_null_kmh']
        self._alpha = cfg['ema_alpha']
        self._pw = cfg['pitch_width_m']
        self._pl = cfg['pitch_length_m']
        self._min_frames = cfg['low_confidence_min_frames']
        self._gw = cfg['heatmap_grid_w']
        self._gh = cfg['heatmap_grid_h']

        # Per-track accumulators
        self._frames: dict = defaultdict(int)       # track_id → frame count
        self._team: dict = {}
        self._distance: dict = defaultdict(float)
        self._top_speed: dict = defaultdict(float)
        self._last_pos: dict = {}                   # track_id → (x, y)
        self._last_ema: dict = {}
        self._sprint_buf: dict = defaultdict(int)   # consecutive fast frames
        self._sprint_count: dict = defaultdict(int)
        self._sprint_dist: dict = defaultdict(float)
        self._in_sprint: dict = defaultdict(bool)
        self._possession: dict = defaultdict(int)
        self._poss_buf: dict = defaultdict(int)     # consecutive near-ball frames
        self._heatmap: dict = {}
        # Team-level
        self._team_poss: dict = defaultdict(int)    # team → possession frames
        self._compactness: dict = defaultdict(list)
        self._def_line: dict = defaultdict(list)

    def update(self, frames: list[PlayerFrame], ball_states: list[BallState]) -> None:
        """Process one frame-batch (typically 1 frame)."""
        ball = ball_states[-1] if ball_states else None

        for pf in frames:
            tid = pf.track_id
            self._team[tid] = pf.team
            self._frames[tid] += 1

            # Skip NaN positions (invalid homography)
            if not pf.homography_valid or math.isnan(pf.pitch_x):
                continue

            # EMA position smoothing
            if tid not in self._last_ema:
                self._last_ema[tid] = np.array([pf.pitch_x, pf.pitch_y])
            ema = self._alpha * np.array([pf.pitch_x, pf.pitch_y]) + \
                  (1 - self._alpha) * self._last_ema[tid]
            self._last_ema[tid] = ema

            # Distance
            if tid in self._last_pos:
                d = math.hypot(ema[0] - self._last_pos[tid][0],
                               ema[1] - self._last_pos[tid][1])
                self._distance[tid] += d
                speed_ms = d * self._fps
                speed_kmh = speed_ms * 3.6
                self._top_speed[tid] = max(self._top_speed[tid], speed_kmh)

                # Sprint detection
                if speed_ms >= self._sprint_ms:
                    self._sprint_buf[tid] += 1
                    if self._sprint_buf[tid] >= self._sprint_db and not self._in_sprint[tid]:
                        self._sprint_count[tid] += 1
                        self._in_sprint[tid] = True
                    if self._in_sprint[tid]:
                        self._sprint_dist[tid] += d
                else:
                    self._sprint_buf[tid] = 0
                    self._in_sprint[tid] = False

            self._last_pos[tid] = (ema[0], ema[1])

            # Heatmap
            if tid not in self._heatmap:
                self._heatmap[tid] = np.zeros((self._gh, self._gw))
            gx = int(np.clip(pf.pitch_x / self._pw * self._gw, 0, self._gw - 1))
            gy = int(np.clip(pf.pitch_y / self._pl * self._gh, 0, self._gh - 1))
            self._heatmap[tid][gy, gx] += 1

            # Possession
            if ball is not None and not ball.in_flight:
                dist_to_ball = math.hypot(ema[0] - ball.x, ema[1] - ball.y)
                if dist_to_ball < 2.0:  # within 2 m
                    self._poss_buf[tid] += 1
                    if self._poss_buf[tid] >= self._poss_gate:
                        self._possession[tid] += 1
                        self._team_poss[pf.team] += 1
                else:
                    self._poss_buf[tid] = 0
            else:
                self._poss_buf[tid] = 0

    def finalise(self) -> MatchStats:
        """Compute and return final MatchStats."""
        players = {}
        for tid, count in self._frames.items():
            low_conf = count < self._min_frames
            zones = self._velocity_zones(tid)
            players[tid] = PlayerStats(
                track_id=tid,
                team=self._team.get(tid, 'A'),
                distance_m=round(self._distance[tid], 2),
                top_speed_kmh=round(self._top_speed[tid], 2),
                velocity_zones=zones,
                sprint_count=self._sprint_count[tid],
                sprint_distance_m=round(self._sprint_dist[tid], 2),
                possession_frames=self._possession[tid],
                heatmap=self._heatmap.get(tid, np.zeros((self._gh, self._gw))),
                low_confidence=low_conf,
            )

        total_poss = sum(self._team_poss.values()) or 1
        team_possession = {
            t: round(v / total_poss, 3) for t, v in self._team_poss.items()
        }
        low_conf_players = [tid for tid, s in players.items() if s.low_confidence]

        return MatchStats(
            players=players,
            team_possession=team_possession,
            team_compactness=dict(self._compactness),
            defensive_line_height=dict(self._def_line),
            total_frames_tracked=sum(self._frames.values()),
            low_confidence_players=low_conf_players,
        )

    def _velocity_zones(self, tid: int) -> dict:
        """Approximate zone split from distance (placeholder — real impl needs per-frame speeds)."""
        return {'walk': 0.0, 'jog': 0.0, 'run': 0.0, 'sprint': self._sprint_dist[tid]}
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_analytics.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/analytics.py tests/cv/test_analytics.py
git commit -m "feat(cv): implement analytics.py — distance, sprints, possession, heatmap"
```

---

## Task 5: homography.py

**Goal:** Compute per-frame pitch-to-image homography using RANSAC, with EMA smoothing and a rolling 10-frame Lucas-Kanade median check to prevent spurious recomputes from tripod vibration.

**Files:**
- Create: `cv/homography.py`
- Create: `tests/cv/test_homography.py`

**Acceptance Criteria:**
- [ ] `HomographyResult.valid=False` when frame has no detectable pitch lines
- [ ] `HomographyResult.valid=True` with a near-identity H on a synthetic frame with clear grid lines
- [ ] `should_recompute()` returns True only when rolling median shift exceeds threshold
- [ ] `residual_px` field is populated on every call

**Verify:** `pytest tests/cv/test_homography.py -v` → `4 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_homography.py
import numpy as np
import pytest
import cv2
from cv.homography import HomographyEstimator


CFG = {
    'lk_median_threshold_px': 10.0,
    'lk_window_frames': 5,
    'ema_alpha': 0.15,
    'ransac_reproj_threshold': 5.0,
    'residual_reject_px': 20.0,
}


def _blank_frame(h=720, w=1280):
    return np.zeros((h, w, 3), dtype=np.uint8)


def _green_frame_with_lines(h=720, w=1280):
    """Synthetic pitch frame: green background with white lines."""
    frame = np.full((h, w, 3), (60, 180, 40), dtype=np.uint8)  # green
    # Draw a rectangle representing pitch boundary
    cv2.rectangle(frame, (80, 60), (w - 80, h - 60), (255, 255, 255), 3)
    cv2.line(frame, (w // 2, 60), (w // 2, h - 60), (255, 255, 255), 3)
    return frame


def test_invalid_on_blank_frame():
    est = HomographyEstimator(CFG)
    result = est.process(_blank_frame())
    assert result.valid is False


def test_residual_always_populated():
    est = HomographyEstimator(CFG)
    result = est.process(_blank_frame())
    assert isinstance(result.residual_px, float)


def test_should_recompute_false_small_shift():
    est = HomographyEstimator(CFG)
    # Feed 5 frames with tiny shift (1px) — should NOT trigger recompute
    for _ in range(CFG['lk_window_frames']):
        est._lk_shifts.append(1.0)
    assert est.should_recompute() is False


def test_should_recompute_true_large_shift():
    est = HomographyEstimator(CFG)
    # Feed shifts well above threshold
    for _ in range(CFG['lk_window_frames']):
        est._lk_shifts.append(CFG['lk_median_threshold_px'] + 5.0)
    assert est.should_recompute() is True
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_homography.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/homography.py`**

```python
# cv/homography.py
"""RANSAC homography with EMA smoothing and rolling LK recompute guard."""
import cv2
import numpy as np
from collections import deque
from cv.types import HomographyResult

# Standard FIFA full-pitch corners in metres (origin = top-left)
_PITCH_CORNERS_M = np.array([
    [0.0,   0.0],
    [68.0,  0.0],
    [68.0, 105.0],
    [0.0,  105.0],
], dtype=np.float32)


class HomographyEstimator:
    """
    Estimates homography from pitch-line keypoints in each frame.
    Keeps an EMA-smoothed matrix and a rolling LK shift buffer.
    """

    def __init__(self, cfg: dict):
        self._thresh = cfg['ransac_reproj_threshold']
        self._ema_alpha = cfg['ema_alpha']
        self._reject_px = cfg['residual_reject_px']
        self._lk_threshold = cfg['lk_median_threshold_px']
        self._lk_window = cfg['lk_window_frames']
        self._lk_shifts: deque = deque(maxlen=self._lk_window)
        self._H_ema: np.ndarray | None = None
        self._prev_gray: np.ndarray | None = None

    def process(self, frame: np.ndarray) -> HomographyResult:
        """Compute (or reuse) homography for this frame."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Optical flow shift tracking
        if self._prev_gray is not None:
            shift = self._estimate_lk_shift(self._prev_gray, gray)
            self._lk_shifts.append(shift)
        self._prev_gray = gray.copy()

        # Detect pitch lines
        src_pts = self._detect_pitch_keypoints(frame)
        if src_pts is None or len(src_pts) < 4:
            return HomographyResult(H=self._H_ema, valid=False, residual_px=999.0)

        # RANSAC homography
        H, mask = cv2.findHomography(src_pts, _PITCH_CORNERS_M, cv2.RANSAC, self._thresh)
        if H is None:
            return HomographyResult(H=self._H_ema, valid=False, residual_px=999.0)

        residual = self._compute_residual(H, src_pts, _PITCH_CORNERS_M, mask)

        if residual > self._reject_px:
            return HomographyResult(H=self._H_ema, valid=False, residual_px=float(residual))

        # EMA smooth
        if self._H_ema is None:
            self._H_ema = H.copy()
        else:
            self._H_ema = self._ema_alpha * H + (1 - self._ema_alpha) * self._H_ema

        return HomographyResult(H=self._H_ema.copy(), valid=True, residual_px=float(residual))

    def should_recompute(self) -> bool:
        """True when rolling median LK shift exceeds threshold."""
        if len(self._lk_shifts) < self._lk_window:
            return False
        return float(np.median(self._lk_shifts)) > self._lk_threshold

    # ------------------------------------------------------------------ #
    @staticmethod
    def _estimate_lk_shift(prev: np.ndarray, curr: np.ndarray) -> float:
        """Return median optical-flow magnitude between two grayscale frames."""
        pts = cv2.goodFeaturesToTrack(prev, maxCorners=100, qualityLevel=0.01, minDistance=10)
        if pts is None or len(pts) == 0:
            return 0.0
        next_pts, status, _ = cv2.calcOpticalFlowPyrLK(prev, curr, pts, None)
        good_prev = pts[status.flatten() == 1]
        good_next = next_pts[status.flatten() == 1]
        if len(good_prev) == 0:
            return 0.0
        shifts = np.linalg.norm(good_next - good_prev, axis=2).flatten()
        return float(np.median(shifts))

    @staticmethod
    def _detect_pitch_keypoints(frame: np.ndarray) -> np.ndarray | None:
        """
        Detect pitch-line intersections as source keypoints.
        Returns Nx1x2 float32 array or None.
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # Mask: non-green areas (likely lines or players)
        green_mask = cv2.inRange(hsv, (35, 40, 40), (85, 255, 255))
        line_mask = cv2.bitwise_not(green_mask)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray_lines = cv2.bitwise_and(gray, gray, mask=line_mask)
        edges = cv2.Canny(gray_lines, 50, 150)
        corners = cv2.goodFeaturesToTrack(edges, maxCorners=50,
                                          qualityLevel=0.01, minDistance=20)
        return corners

    @staticmethod
    def _compute_residual(H, src, dst, mask) -> float:
        if mask is None or mask.sum() == 0:
            return 999.0
        src_m = src[mask.flatten() == 1].reshape(-1, 1, 2)
        dst_m = dst[mask.flatten() == 1].reshape(-1, 1, 2)
        projected = cv2.perspectiveTransform(src_m.astype(np.float32), H)
        errs = np.linalg.norm(projected.reshape(-1, 2) - dst_m.reshape(-1, 2), axis=1)
        return float(errs.mean()) if len(errs) else 999.0
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_homography.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/homography.py tests/cv/test_homography.py
git commit -m "feat(cv): implement homography.py — RANSAC + EMA + rolling LK recompute guard"
```

---

## Task 6: exporters.py

**Goal:** Write pipeline output — `players.csv`, `ball.csv`, `events.csv`, `match_summary.json`, and per-player heatmap PNGs — from a `MatchStats` object.

**Files:**
- Create: `cv/exporters.py`
- Create: `tests/cv/test_exporters.py`

**Acceptance Criteria:**
- [ ] `players.csv` has correct headers and one row per player
- [ ] `match_summary.json` contains `players`, `team_possession`, and `low_confidence_players` keys
- [ ] `events.csv` contains zero rows when no sprints occurred
- [ ] Heatmap PNG written to `heatmaps/{track_id}.png`
- [ ] `low_confidence=True` players appear in `low_confidence_players` list in JSON

**Verify:** `pytest tests/cv/test_exporters.py -v` → `5 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_exporters.py
import json
import os
import csv
import pytest
import numpy as np
import tempfile
from cv.types import PlayerStats, MatchStats
from cv import exporters


def _make_stats(low_confidence=False):
    p = PlayerStats(
        track_id=7, team='A',
        distance_m=1234.5, top_speed_kmh=28.3,
        velocity_zones={'walk': 10.0, 'jog': 20.0, 'run': 30.0, 'sprint': 5.0},
        sprint_count=3, sprint_distance_m=45.6,
        possession_frames=120,
        heatmap=np.ones((34, 52)),
        low_confidence=low_confidence,
    )
    return MatchStats(
        players={7: p},
        team_possession={'A': 0.6, 'B': 0.4},
        team_compactness={},
        defensive_line_height={},
        total_frames_tracked=2700,
        low_confidence_players=[7] if low_confidence else [],
    )


def test_players_csv_headers_and_row():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(), tmp)
        path = os.path.join(tmp, 'players.csv')
        assert os.path.exists(path)
        with open(path) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert len(rows) == 1
        assert rows[0]['track_id'] == '7'
        assert rows[0]['team'] == 'A'
        assert float(rows[0]['distance_m']) == pytest.approx(1234.5)


def test_match_summary_json_keys():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(), tmp)
        path = os.path.join(tmp, 'match_summary.json')
        assert os.path.exists(path)
        data = json.loads(open(path).read())
        assert 'players' in data
        assert 'team_possession' in data
        assert 'low_confidence_players' in data
        assert data['team_possession']['A'] == pytest.approx(0.6)


def test_events_csv_empty_when_no_sprints():
    stats = _make_stats()
    stats.players[7].sprint_count = 0
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(stats, tmp)
        path = os.path.join(tmp, 'events.csv')
        with open(path) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 0


def test_heatmap_png_written():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(), tmp)
        png = os.path.join(tmp, 'heatmaps', '7.png')
        assert os.path.exists(png)


def test_low_confidence_in_summary():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(low_confidence=True), tmp)
        data = json.loads(open(os.path.join(tmp, 'match_summary.json')).read())
        assert 7 in data['low_confidence_players']
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_exporters.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/exporters.py`**

```python
# cv/exporters.py
"""Write pipeline output: CSVs, match_summary.json, heatmap PNGs."""
import csv
import json
import os
import numpy as np
from PIL import Image
from cv.types import MatchStats


_PLAYERS_HEADERS = [
    'track_id', 'team', 'distance_m', 'top_speed_kmh',
    'sprint_count', 'sprint_distance_m', 'possession_frames',
    'walk_s', 'jog_s', 'run_s', 'sprint_s', 'low_confidence',
]

_EVENTS_HEADERS = [
    'track_id', 'team', 'event_type', 'sprint_count', 'sprint_distance_m',
]


def write(stats: MatchStats, output_dir: str) -> None:
    """Write all output files to output_dir."""
    os.makedirs(output_dir, exist_ok=True)
    _write_players_csv(stats, output_dir)
    _write_events_csv(stats, output_dir)
    _write_match_summary(stats, output_dir)
    _write_heatmaps(stats, output_dir)


def _write_players_csv(stats: MatchStats, d: str) -> None:
    with open(os.path.join(d, 'players.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=_PLAYERS_HEADERS)
        w.writeheader()
        for tid, p in stats.players.items():
            w.writerow({
                'track_id': tid,
                'team': p.team,
                'distance_m': p.distance_m,
                'top_speed_kmh': p.top_speed_kmh,
                'sprint_count': p.sprint_count,
                'sprint_distance_m': p.sprint_distance_m,
                'possession_frames': p.possession_frames,
                'walk_s': p.velocity_zones.get('walk', 0),
                'jog_s': p.velocity_zones.get('jog', 0),
                'run_s': p.velocity_zones.get('run', 0),
                'sprint_s': p.velocity_zones.get('sprint', 0),
                'low_confidence': p.low_confidence,
            })


def _write_events_csv(stats: MatchStats, d: str) -> None:
    with open(os.path.join(d, 'events.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=_EVENTS_HEADERS)
        w.writeheader()
        for tid, p in stats.players.items():
            if p.sprint_count > 0:
                w.writerow({
                    'track_id': tid,
                    'team': p.team,
                    'event_type': 'sprint_summary',
                    'sprint_count': p.sprint_count,
                    'sprint_distance_m': p.sprint_distance_m,
                })


def _write_match_summary(stats: MatchStats, d: str) -> None:
    summary = {
        'total_frames_tracked': stats.total_frames_tracked,
        'team_possession': stats.team_possession,
        'low_confidence_players': stats.low_confidence_players,
        'players': {
            str(tid): {
                'team': p.team,
                'distance_m': p.distance_m,
                'top_speed_kmh': p.top_speed_kmh,
                'sprint_count': p.sprint_count,
                'possession_frames': p.possession_frames,
                'low_confidence': p.low_confidence,
            }
            for tid, p in stats.players.items()
        },
    }
    with open(os.path.join(d, 'match_summary.json'), 'w') as f:
        json.dump(summary, f, indent=2)


def _write_heatmaps(stats: MatchStats, d: str) -> None:
    hmap_dir = os.path.join(d, 'heatmaps')
    os.makedirs(hmap_dir, exist_ok=True)
    for tid, p in stats.players.items():
        grid = p.heatmap
        if grid.max() > 0:
            norm = (grid / grid.max() * 255).astype(np.uint8)
        else:
            norm = grid.astype(np.uint8)
        img = Image.fromarray(norm, mode='L')
        img.save(os.path.join(hmap_dir, f'{tid}.png'))
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_exporters.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/exporters.py tests/cv/test_exporters.py
git commit -m "feat(cv): implement exporters.py — CSV, JSON, heatmap PNG output"
```

---

## Task 7: scene_validator.py

**Goal:** Filter out non-gameplay frames (replays, close-ups, crowd shots) before expensive YOLO inference using a green-ratio check and a frame-diff check.

**Files:**
- Create: `cv/scene_validator.py`
- Create: `tests/cv/test_scene_validator.py`

**Acceptance Criteria:**
- [ ] A solid-green frame passes (above `min_green_ratio`)
- [ ] A solid-red frame is rejected (below green ratio)
- [ ] An abrupt scene cut (large frame diff) is rejected
- [ ] Two identical frames pass the diff check
- [ ] `SceneValidator` resets correctly after `reset()`

**Verify:** `pytest tests/cv/test_scene_validator.py -v` → `5 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_scene_validator.py
import numpy as np
import pytest
import cv2
from cv.scene_validator import SceneValidator


CFG = {'min_green_ratio': 0.25, 'max_frame_diff': 0.6}


def _green_frame(h=100, w=100):
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:, :] = [60, 180, 40]  # BGR green
    return frame


def _red_frame(h=100, w=100):
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:, :] = [0, 0, 200]  # BGR red
    return frame


def test_green_frame_passes():
    sv = SceneValidator(CFG)
    assert sv.is_gameplay(_green_frame()) is True


def test_red_frame_rejected():
    sv = SceneValidator(CFG)
    assert sv.is_gameplay(_red_frame()) is False


def test_abrupt_cut_rejected():
    sv = SceneValidator(CFG)
    sv.is_gameplay(_green_frame())     # establishes previous frame
    # White frame — maximally different
    white = np.ones((100, 100, 3), dtype=np.uint8) * 255
    assert sv.is_gameplay(white) is False


def test_identical_frames_pass():
    sv = SceneValidator(CFG)
    frame = _green_frame()
    sv.is_gameplay(frame)
    assert sv.is_gameplay(frame.copy()) is True


def test_reset_clears_previous_frame():
    sv = SceneValidator(CFG)
    sv.is_gameplay(_green_frame())
    sv.reset()
    # After reset, no previous frame → diff check skipped → green frame passes
    assert sv.is_gameplay(_green_frame()) is True
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_scene_validator.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/scene_validator.py`**

```python
# cv/scene_validator.py
"""Filter non-gameplay frames before YOLO inference."""
import cv2
import numpy as np


class SceneValidator:
    """
    Stateful validator: keeps track of the last accepted frame for diff check.
    Call is_gameplay() per frame; call reset() at start of new clip/segment.
    """

    def __init__(self, cfg: dict):
        self._min_green = cfg['min_green_ratio']
        self._max_diff = cfg['max_frame_diff']
        self._prev_gray: np.ndarray | None = None

    def is_gameplay(self, frame: np.ndarray) -> bool:
        """
        Return True if frame appears to show live pitch gameplay.
        Runs two checks in order; fails fast.
        """
        if not self._check_green_ratio(frame):
            return False
        if not self._check_frame_diff(frame):
            return False
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        self._prev_gray = gray
        return True

    def reset(self) -> None:
        """Clear state — call at start of each new video segment."""
        self._prev_gray = None

    # ------------------------------------------------------------------ #
    def _check_green_ratio(self, frame: np.ndarray) -> bool:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        h, s = hsv[:, :, 0], hsv[:, :, 1]
        green = (h >= 35) & (h <= 85) & (s > 40)
        ratio = green.sum() / green.size
        return ratio >= self._min_green

    def _check_frame_diff(self, frame: np.ndarray) -> bool:
        if self._prev_gray is None:
            return True
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        prev_r = cv2.resize(self._prev_gray, (64, 64)).astype(float)
        curr_r = cv2.resize(gray, (64, 64)).astype(float)
        diff = np.abs(prev_r - curr_r).mean() / 255.0
        return diff <= self._max_diff
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_scene_validator.py -v
```

Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add cv/scene_validator.py tests/cv/test_scene_validator.py
git commit -m "feat(cv): implement scene_validator.py — green ratio + frame diff gameplay filter"
```

---

## Task 8: main.py

**Goal:** Wire all modules together into a single `run()` function that processes a video from S3 end-to-end, checkpointing every 500 frames and writing results back to S3.

**Files:**
- Create: `cv/main.py`
- Create: `tests/cv/test_main.py`

**Acceptance Criteria:**
- [ ] `run()` calls `checkpoint.load()` before processing and resumes from checkpoint if one exists
- [ ] `run()` calls `checkpoint.save()` every `interval_frames` frames
- [ ] `run()` calls `update_meta()` at start (`processing`) and end (`done`, `progress=100`)
- [ ] When all frames are non-gameplay (rejected by `scene_validator`), `run()` completes without crash and writes empty-but-valid output

**Verify:** `pytest tests/cv/test_main.py -v` → `4 passed`

**Steps:**

- [ ] **Step 1: Write failing tests**

```python
# tests/cv/test_main.py
import pytest
from unittest.mock import MagicMock, patch, call
from cv import main as cv_main


def _base_cfg():
    return {
        'model': {'yolo_weights': 'yolov8n.pt', 'yolo_imgsz': 640,
                  'batch_size': 4, 'stride': 1},
        'team_classifier': {'n_clusters': 5, 'temporal_vote_frames': 5,
                            'hsv_mask_h_low': 35, 'hsv_mask_h_high': 85,
                            'hsv_mask_s_min': 40},
        'homography': {'lk_median_threshold_px': 10, 'lk_window_frames': 5,
                       'ema_alpha': 0.15, 'ransac_reproj_threshold': 5.0,
                       'residual_reject_px': 20.0},
        'ball_tracker': {'kalman_process_noise': 0.1, 'kalman_measurement_noise': 1.0,
                         'max_interpolation_frames': 5, 'id_switch_guard_kmh': 42.0,
                         'possession_null_kmh': 30.0, 'fps_assumed': 25.0},
        'analytics': {'sprint_kmh': 21.0, 'sprint_debounce_frames': 3,
                      'possession_gate_frames': 8, 'possession_null_kmh': 30.0,
                      'ema_alpha': 0.35, 'pitch_width_m': 68.0, 'pitch_length_m': 105.0,
                      'low_confidence_min_frames': 50, 'heatmap_grid_w': 52,
                      'heatmap_grid_h': 34, 'fps_assumed': 25.0},
        'checkpoint': {'interval_frames': 2},
        'scene_validator': {'min_green_ratio': 0.0, 'max_frame_diff': 1.0},
    }


@patch('cv.main.checkpoint')
@patch('cv.main.cv2')
@patch('cv.main.YOLO')
@patch('cv.main.boto3')
def test_loads_checkpoint_on_start(mock_boto3, mock_yolo, mock_cv2, mock_ckpt):
    mock_ckpt.load.return_value = None
    mock_cv2.VideoCapture.return_value.__enter__ = lambda s: s
    mock_cv2.VideoCapture.return_value.__exit__ = MagicMock(return_value=False)
    cap = MagicMock()
    cap.read.return_value = (False, None)
    cap.isOpened.return_value = True
    mock_cv2.VideoCapture.return_value = cap
    mock_yolo.return_value = MagicMock()

    cfg = _base_cfg()
    with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
         patch('cv.main._upload_results'), \
         patch('cv.main._update_meta'):
        cv_main.run('jobA', 'jobs/jobA/video.mp4', 'bucket', cfg)

    mock_ckpt.load.assert_called_once_with('jobA', 'bucket', s3_client=mock_boto3.client())


@patch('cv.main.checkpoint')
@patch('cv.main.cv2')
@patch('cv.main.YOLO')
@patch('cv.main.boto3')
def test_update_meta_called_at_start_and_end(mock_boto3, mock_yolo, mock_cv2, mock_ckpt):
    mock_ckpt.load.return_value = None
    cap = MagicMock()
    cap.read.return_value = (False, None)
    mock_cv2.VideoCapture.return_value = cap
    mock_yolo.return_value = MagicMock()

    cfg = _base_cfg()
    meta_calls = []

    with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
         patch('cv.main._upload_results'), \
         patch('cv.main._update_meta', side_effect=lambda *a, **kw: meta_calls.append(kw)):
        cv_main.run('jobB', 'jobs/jobB/video.mp4', 'bucket', cfg)

    statuses = [c.get('status') for c in meta_calls]
    assert 'processing' in statuses
    assert 'done' in statuses


@patch('cv.main.checkpoint')
@patch('cv.main.cv2')
@patch('cv.main.YOLO')
@patch('cv.main.boto3')
def test_empty_video_completes_without_crash(mock_boto3, mock_yolo, mock_cv2, mock_ckpt):
    mock_ckpt.load.return_value = None
    cap = MagicMock()
    cap.read.return_value = (False, None)  # immediately EOF
    mock_cv2.VideoCapture.return_value = cap
    mock_yolo.return_value = MagicMock()

    cfg = _base_cfg()
    with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
         patch('cv.main._upload_results') as mock_upload, \
         patch('cv.main._update_meta'):
        cv_main.run('jobC', 'jobs/jobC/video.mp4', 'bucket', cfg)

    mock_upload.assert_called_once()  # results still written (empty)


@patch('cv.main.checkpoint')
@patch('cv.main.cv2')
@patch('cv.main.YOLO')
@patch('cv.main.boto3')
def test_checkpoint_called_at_interval(mock_boto3, mock_yolo, mock_cv2, mock_ckpt):
    import numpy as np
    mock_ckpt.load.return_value = None
    mock_ckpt.should_checkpoint.side_effect = lambda idx, interval: idx > 0 and idx % interval == 0

    green = np.full((100, 100, 3), [60, 180, 40], dtype=np.uint8)
    call_count = [0]

    def fake_read():
        call_count[0] += 1
        if call_count[0] > 6:
            return False, None
        return True, green

    cap = MagicMock()
    cap.read.side_effect = fake_read
    mock_cv2.VideoCapture.return_value = cap
    mock_cv2.cvtColor.return_value = green

    yolo_result = MagicMock()
    yolo_result.boxes.xyxy.cpu().numpy.return_value = np.zeros((0, 4))
    yolo_result.boxes.cls.cpu().numpy.return_value = np.zeros(0)
    yolo_result.boxes.conf.cpu().numpy.return_value = np.zeros(0)
    mock_yolo.return_value.return_value = [yolo_result]

    cfg = _base_cfg()
    with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
         patch('cv.main._upload_results'), \
         patch('cv.main._update_meta'):
        cv_main.run('jobD', 'jobs/jobD/video.mp4', 'bucket', cfg)

    assert mock_ckpt.save.called
```

- [ ] **Step 2: Run tests — expect failure**

```bash
pytest tests/cv/test_main.py -v
```

Expected: `ImportError`

- [ ] **Step 3: Implement `cv/main.py`**

```python
# cv/main.py
"""
sl2 CV pipeline orchestrator.
Entry point: run(job_id, video_s3_key, results_bucket, cfg)
"""
import os
import json
import tempfile
import subprocess
import boto3
import cv2
import numpy as np
from ultralytics import YOLO
import supervision as sv

from cv import checkpoint
from cv.types import PlayerFrame, BallState
from cv.scene_validator import SceneValidator
from cv.homography import HomographyEstimator
from cv.ball_tracker import BallTracker
from cv.team_classifier import classify as classify_teams
from cv.analytics import AnalyticsEngine
from cv import exporters


def run(
    job_id: str,
    video_s3_key: str,
    results_bucket: str,
    cfg: dict,
    s3_client=None,
) -> None:
    """Full pipeline: download → process → upload results."""
    if s3_client is None:
        s3_client = boto3.client('s3')

    _update_meta(s3_client, results_bucket, job_id, status='processing', progress=5)

    # Resume from checkpoint if available
    ckpt = checkpoint.load(job_id, results_bucket, s3_client=s3_client)
    start_frame = ckpt['frame_idx'] if ckpt else 0

    with tempfile.TemporaryDirectory() as tmp:
        video_path = _download_video(s3_client, results_bucket, video_s3_key, tmp)
        output_dir = os.path.join(tmp, 'results')
        os.makedirs(output_dir, exist_ok=True)

        # Extract PTS timestamps via ffprobe
        pts_map = _extract_pts(video_path)

        # Initialise components
        model_cfg = cfg['model']
        model = YOLO(model_cfg['yolo_weights'])
        tracker = sv.ByteTrack()
        scene_val = SceneValidator(cfg['scene_validator'])
        homog = HomographyEstimator(cfg['homography'])
        ball_tk = BallTracker(cfg['ball_tracker'])
        analytics = AnalyticsEngine(cfg['analytics'])

        stride = model_cfg['stride']
        batch_size = model_cfg['batch_size']
        ckpt_interval = cfg['checkpoint']['interval_frames']
        crop_buffer: dict = {}   # track_id → list of crops (for team classifier)
        team_assignments: dict = {}

        cap = cv2.VideoCapture(video_path)
        frame_idx = 0
        batch_frames, batch_indices = [], []

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx < start_frame:
                frame_idx += 1
                continue

            if frame_idx % stride != 0:
                frame_idx += 1
                continue

            pts = pts_map.get(frame_idx, frame_idx / cfg['analytics'].get('fps_assumed', 25.0))

            if not scene_val.is_gameplay(frame):
                frame_idx += 1
                continue

            batch_frames.append((frame, pts, frame_idx))
            batch_indices.append(frame_idx)

            if len(batch_frames) < batch_size and not _is_near_end(cap):
                frame_idx += 1
                continue

            # --- Process batch ---
            _process_batch(
                batch_frames, model, tracker, homog, ball_tk,
                crop_buffer, team_assignments, analytics,
                cfg['team_classifier'],
            )

            # Checkpoint
            if checkpoint.should_checkpoint(frame_idx, ckpt_interval):
                checkpoint.save(
                    job_id, frame_idx, pts,
                    {'team_assignments': team_assignments},
                    results_bucket, s3_client=s3_client,
                )
                progress = min(90, 15 + int(frame_idx / max(len(pts_map), 1) * 75))
                _update_meta(s3_client, results_bucket, job_id,
                             status='processing', progress=progress)

            batch_frames, batch_indices = [], []
            frame_idx += 1

        cap.release()

        stats = analytics.finalise()
        exporters.write(stats, output_dir)
        _upload_results(s3_client, results_bucket, job_id, output_dir)
        _update_meta(s3_client, results_bucket, job_id, status='done', progress=100)


# ------------------------------------------------------------------ helpers

def _process_batch(batch, model, tracker, homog, ball_tk,
                   crop_buffer, team_assignments, analytics, team_cfg):
    imgs = [f for f, pts, idx in batch]
    results = model(imgs, verbose=False)

    for (frame, pts, frame_idx), result in zip(batch, results):
        boxes = result.boxes
        xyxy = boxes.xyxy.cpu().numpy()
        clss = boxes.cls.cpu().numpy().astype(int)
        confs = boxes.conf.cpu().numpy()

        # Homography
        hom = homog.process(frame)

        # Ball detections
        ball_mask = clss == 32
        if ball_mask.any():
            bx = xyxy[ball_mask][0]
            cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            ball_state = ball_tk.update(cx, cy, pts, detected=True)
        else:
            ball_state = ball_tk.update(0, 0, pts, detected=False)

        # Player detections → ByteTrack
        person_mask = clss == 0
        if person_mask.any():
            det = sv.Detections(
                xyxy=xyxy[person_mask],
                confidence=confs[person_mask],
                class_id=clss[person_mask],
            )
            det = tracker.update_with_detections(det)

            for i, tid in enumerate(det.tracker_id or []):
                bx = det.xyxy[i]
                cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2

                # Crop for team classifier
                x1, y1, x2, y2 = map(int, bx)
                h, w = frame.shape[:2]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)
                crop = frame[y1:y2, x1:x2]
                if crop.size > 0:
                    crop_buffer.setdefault(tid, []).append(crop)
                    # Re-classify when buffer reaches temporal_vote_frames
                    tf = 15
                    if len(crop_buffer[tid]) >= tf:
                        new_assign = classify_teams(
                            {tid: crop_buffer[tid][-tf:]},
                            n_clusters=min(5, len(team_assignments) + 1),
                        )
                        team_assignments.update(new_assign)
                        crop_buffer[tid] = crop_buffer[tid][-tf:]

                team = team_assignments.get(tid, 'A')
                # Project to pitch coords
                if hom.valid and hom.H is not None:
                    import cv2 as _cv2
                    pt = _cv2.perspectiveTransform(
                        np.array([[[cx, cy]]], dtype=np.float32), hom.H
                    )
                    pitch_x, pitch_y = float(pt[0, 0, 0]), float(pt[0, 0, 1])
                else:
                    pitch_x, pitch_y = float('nan'), float('nan')

                pf = PlayerFrame(
                    track_id=int(tid), team=team, pts=pts,
                    img_x=cx, img_y=cy,
                    pitch_x=pitch_x, pitch_y=pitch_y,
                    homography_valid=hom.valid,
                )
                analytics.update([pf], [ball_state])
        else:
            analytics.update([], [ball_state])


def _extract_pts(video_path: str) -> dict:
    """Extract frame_idx → PTS mapping via ffprobe. Returns {} on failure."""
    try:
        out = subprocess.check_output([
            'ffprobe', '-v', 'quiet', '-select_streams', 'v:0',
            '-show_entries', 'packet=pts_time',
            '-of', 'csv=p=0', video_path,
        ], text=True)
        return {i: float(t) for i, t in enumerate(out.strip().split('\n')) if t}
    except Exception:
        return {}


def _is_near_end(cap) -> bool:
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    pos = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
    return total > 0 and (total - pos) < 2


def _download_video(s3, bucket, key, tmp_dir) -> str:
    local = os.path.join(tmp_dir, 'video.mp4')
    s3.download_file(bucket, key, local)
    return local


def _upload_results(s3, bucket, job_id, output_dir) -> None:
    for root, _, files in os.walk(output_dir):
        for fname in files:
            local = os.path.join(root, fname)
            rel = os.path.relpath(local, output_dir)
            key = f'jobs/{job_id}/results/{rel}'
            s3.upload_file(local, bucket, key)


def _update_meta(s3, bucket, job_id, status: str, progress: int) -> None:
    key = f'jobs/{job_id}/meta.json'
    try:
        resp = s3.get_object(Bucket=bucket, Key=key)
        meta = json.loads(resp['Body'].read())
    except Exception:
        meta = {}
    meta.update({'status': status, 'progress': progress})
    s3.put_object(Bucket=bucket, Key=key,
                  Body=json.dumps(meta), ContentType='application/json')
```

- [ ] **Step 4: Run tests — expect all pass**

```bash
pytest tests/cv/test_main.py -v
```

Expected: `4 passed`

- [ ] **Step 5: Run full test suite**

```bash
pytest tests/cv/ -v
```

Expected: All tests pass across all modules.

- [ ] **Step 6: Commit**

```bash
git add cv/main.py tests/cv/test_main.py
git commit -m "feat(cv): implement main.py — full pipeline orchestrator with checkpoint resume"
```

---

## Task 9: Slim Down modal_pipeline/pipeline.py

**Goal:** Replace the monolithic `modal_pipeline/pipeline.py` with a thin Modal wrapper that delegates to `cv.main.run()`, and update `requirements.txt` to include the cv/ package.

**Files:**
- Modify: `modal_pipeline/pipeline.py`
- Modify: `modal_pipeline/requirements.txt`

**Acceptance Criteria:**
- [ ] `modal_pipeline/pipeline.py` imports `cv.main` and calls `cv.main.run()`
- [ ] `modal_pipeline/requirements.txt` no longer lists `umap-learn`, `transformers`, `sentencepiece` (removed with SigLIP)
- [ ] `modal deploy modal_pipeline/pipeline.py --dry-run` exits 0 (no syntax errors)
- [ ] The Modal `trigger` function still accepts the same JSON body as before: `{job_id, video_s3_key, results_bucket}`

**Verify:** `python -c "import ast; ast.parse(open('modal_pipeline/pipeline.py').read()); print('syntax OK')"` → `syntax OK`

**Steps:**

- [ ] **Step 1: Update `modal_pipeline/requirements.txt`**

```
ultralytics>=8.3
supervision>=0.25
boto3>=1.34
torch
torchvision
scikit-learn>=1.4
opencv-python-headless>=4.9
numpy>=1.26
scipy>=1.12.0
pandas>=2.2.0
matplotlib>=3.8.0
PyYAML>=6.0
Pillow>=10.0
```

(Removed: `transformers`, `sentencepiece`, `umap-learn` — SigLIP no longer used.)

- [ ] **Step 2: Rewrite `modal_pipeline/pipeline.py`**

```python
# modal_pipeline/pipeline.py
"""
sl2.0 — Modal deploy wrapper for the CV pipeline.
Delegates all processing logic to cv.main.run().

DEPLOY:
    modal deploy modal_pipeline/pipeline.py

TRIGGER (POST):
    curl -X POST <modal-web-endpoint-url> \
         -H "Content-Type: application/json" \
         -d '{"job_id":"abc123","video_s3_key":"jobs/abc123/video.mp4","results_bucket":"my-bucket"}'

SECRETS (configure in Modal dashboard):
    modal secret create aws-credentials \
        AWS_ACCESS_KEY_ID=<key> \
        AWS_SECRET_ACCESS_KEY=<secret> \
        AWS_DEFAULT_REGION=us-east-1
"""
import sys
import os
import yaml
import modal

# ---------------------------------------------------------------------------
# App + image
# ---------------------------------------------------------------------------

app = modal.App("pitchscout-lab")

cv_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("libgl1", "libglib2.0-0", "ffmpeg")
    .pip_install_from_requirements("/root/modal_pipeline/requirements.txt")
    .copy_local_dir("cv", "/root/cv")
    .copy_local_file("modal_pipeline/requirements.txt", "/root/modal_pipeline/requirements.txt")
)

trigger_image = modal.Image.debian_slim().pip_install("fastapi[standard]>=0.100", "boto3>=1.34")

# ---------------------------------------------------------------------------
# GPU worker
# ---------------------------------------------------------------------------

@app.function(
    image=cv_image,
    gpu="T4",
    timeout=3600,
    secrets=[modal.Secret.from_name("aws-credentials")],
)
def run_pipeline(job_id: str, video_s3_key: str, results_bucket: str) -> dict:
    """Run the full cv pipeline for one job."""
    sys.path.insert(0, "/root")
    import cv.main as cv_main

    cfg_path = os.path.join(os.path.dirname(__file__), '..', 'cv', 'config.yaml')
    cfg_path = os.path.abspath(cfg_path)
    if not os.path.exists(cfg_path):
        cfg_path = "/root/cv/config.yaml"

    with open(cfg_path) as f:
        cfg = yaml.safe_load(f)

    try:
        cv_main.run(job_id, video_s3_key, results_bucket, cfg)
        return {"status": "done", "job_id": job_id}
    except Exception as exc:
        import boto3, json
        s3 = boto3.client("s3")
        key = f"jobs/{job_id}/meta.json"
        try:
            meta = json.loads(s3.get_object(Bucket=results_bucket, Key=key)["Body"].read())
        except Exception:
            meta = {}
        meta.update({"status": "error", "error": str(exc)})
        s3.put_object(Bucket=results_bucket, Key=key,
                      Body=json.dumps(meta), ContentType="application/json")
        raise

# ---------------------------------------------------------------------------
# HTTP trigger
# ---------------------------------------------------------------------------

@app.function(image=trigger_image, secrets=[modal.Secret.from_name("aws-credentials")])
@modal.web_endpoint(method="POST")
def trigger(body: dict) -> dict:
    """Receive job request and spawn GPU worker."""
    job_id = body["job_id"]
    video_s3_key = body["video_s3_key"]
    results_bucket = body["results_bucket"]

    run_pipeline.spawn(job_id, video_s3_key, results_bucket)
    return {"status": "queued", "job_id": job_id}
```

- [ ] **Step 3: Verify syntax**

```bash
python -c "import ast; ast.parse(open('modal_pipeline/pipeline.py').read()); print('syntax OK')"
```

Expected: `syntax OK`

- [ ] **Step 4: Run full test suite one final time**

```bash
pytest tests/cv/ -v
```

Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add modal_pipeline/pipeline.py modal_pipeline/requirements.txt
git commit -m "refactor(modal): slim pipeline.py to delegate to cv.main.run()

- Removes SigLIP/UMAP/transformers dependencies
- cv/ package handles all CV logic
- Modal wrapper is now ~80 lines vs 700+"
```

---

## Final Verification

```bash
# All tests green
pytest tests/cv/ -v --tb=short

# Package imports clean
python -c "
from cv.types import BallState, HomographyResult, PlayerFrame, MatchStats
from cv import checkpoint, team_classifier, ball_tracker, analytics
from cv import homography, exporters, scene_validator, main
print('All cv/ imports OK')
"

# Syntax check on modal wrapper
python -c "import ast; ast.parse(open('modal_pipeline/pipeline.py').read()); print('Modal wrapper OK')"
```
