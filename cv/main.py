# cv/main.py
"""
sl2 CV pipeline orchestrator.
Entry point: run(job_id, video_s3_key, results_bucket, cfg)

PTS anchor: ffprobe extracts presentation timestamps before processing starts.
Frame iterator yields (frame, pts) pairs — no timestamp is ever from frame_idx.
"""
import os
import json
import tempfile
import subprocess
import boto3
import cv2
import numpy as np

# Optional GPU deps — not installed in test env; mocked in tests
try:
    from ultralytics import YOLO
except ImportError:  # pragma: no cover
    YOLO = None  # type: ignore[assignment,misc]

try:
    import supervision as sv
except ImportError:  # pragma: no cover
    sv = None  # type: ignore[assignment]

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
        team_cfg = cfg['team_classifier']
        temporal_vote_frames = team_cfg['temporal_vote_frames']

        # crop_buffer: track_id → list of crops (all active tracks)
        crop_buffer: dict = {}
        team_assignments: dict = {}
        frames_since_classify = 0

        cap = cv2.VideoCapture(video_path)
        frame_idx = 0
        batch_frames = []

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

            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            pos = int(cap.get(cv2.CAP_PROP_POS_FRAMES))
            near_end = total > 0 and (total - pos) < 2

            if len(batch_frames) < batch_size and not near_end:
                frame_idx += 1
                continue

            # --- Process batch ---
            _process_batch(
                batch_frames, model, tracker, homog, ball_tk,
                crop_buffer, team_assignments, analytics,
                team_cfg,
            )
            frames_since_classify += len(batch_frames)

            # Re-classify all tracks once per temporal_vote_frames
            if frames_since_classify >= temporal_vote_frames and len(crop_buffer) >= team_cfg['n_clusters']:
                new_assign = classify_teams(
                    {tid: crops[-temporal_vote_frames:] for tid, crops in crop_buffer.items()},
                    n_clusters=team_cfg['n_clusters'],
                )
                team_assignments.update(new_assign)
                frames_since_classify = 0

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

            batch_frames = []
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
        frame_player_frames = []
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

                # Accumulate crop for team classifier (all tracks together)
                x1, y1, x2, y2 = map(int, bx)
                h, w = frame.shape[:2]
                x1, y1 = max(0, x1), max(0, y1)
                x2, y2 = min(w, x2), min(h, y2)
                crop = frame[y1:y2, x1:x2]
                if crop.size > 0:
                    crop_buffer.setdefault(int(tid), []).append(crop)

                team = team_assignments.get(int(tid), 'A')

                # Project to pitch coords
                if hom.valid and hom.H is not None:
                    pt = cv2.perspectiveTransform(
                        np.array([[[cx, cy]]], dtype=np.float32), hom.H
                    )
                    pitch_x, pitch_y = float(pt[0, 0, 0]), float(pt[0, 0, 1])
                else:
                    pitch_x, pitch_y = float('nan'), float('nan')

                frame_player_frames.append(PlayerFrame(
                    track_id=int(tid), team=team, pts=pts,
                    img_x=cx, img_y=cy,
                    pitch_x=pitch_x, pitch_y=pitch_y,
                    homography_valid=hom.valid,
                ))

        analytics.update(frame_player_frames, [ball_state])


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
