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
        'analytics': {'walk_kmh': 7.0, 'jog_kmh': 14.0, 'run_kmh': 21.0,
                      'sprint_kmh': 21.0, 'sprint_debounce_frames': 3,
                      'possession_gate_frames': 8, 'possession_null_kmh': 30.0,
                      'ema_alpha': 0.35, 'pitch_width_m': 68.0, 'pitch_length_m': 105.0,
                      'low_confidence_min_frames': 50, 'heatmap_grid_w': 52,
                      'heatmap_grid_h': 34, 'fps_assumed': 25.0},
        'checkpoint': {'interval_frames': 2},
        'scene_validator': {'min_green_ratio': 0.0, 'max_frame_diff': 1.0},
    }


def _patches():
    """Return common patch context managers for all tests."""
    return [
        patch('cv.main.checkpoint'),
        patch('cv.main.cv2'),
        patch('cv.main.YOLO'),
        patch('cv.main.sv'),
        patch('cv.main.boto3'),
    ]


def test_loads_checkpoint_on_start():
    with patch('cv.main.checkpoint') as mock_ckpt, \
         patch('cv.main.cv2') as mock_cv2, \
         patch('cv.main.YOLO'), patch('cv.main.sv'), patch('cv.main.boto3'):
        mock_ckpt.load.return_value = None
        cap = MagicMock()
        cap.read.return_value = (False, None)
        mock_cv2.VideoCapture.return_value = cap
        with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
             patch('cv.main._upload_results'), patch('cv.main._update_meta'):
            cv_main.run('jobA', 'jobs/jobA/video.mp4', 'bucket', _base_cfg())
    mock_ckpt.load.assert_called_once()


def test_update_meta_called_at_start_and_end():
    with patch('cv.main.checkpoint') as mock_ckpt, \
         patch('cv.main.cv2') as mock_cv2, \
         patch('cv.main.YOLO'), patch('cv.main.sv'), patch('cv.main.boto3'):
        mock_ckpt.load.return_value = None
        cap = MagicMock()
        cap.read.return_value = (False, None)
        mock_cv2.VideoCapture.return_value = cap
        meta_calls = []
        with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
             patch('cv.main._upload_results'), \
             patch('cv.main._update_meta', side_effect=lambda *a, **kw: meta_calls.append(kw)):
            cv_main.run('jobB', 'jobs/jobB/video.mp4', 'bucket', _base_cfg())
    statuses = [c.get('status') for c in meta_calls]
    assert 'processing' in statuses
    assert 'done' in statuses


def test_empty_video_completes_without_crash():
    with patch('cv.main.checkpoint') as mock_ckpt, \
         patch('cv.main.cv2') as mock_cv2, \
         patch('cv.main.YOLO'), patch('cv.main.sv'), patch('cv.main.boto3'):
        mock_ckpt.load.return_value = None
        cap = MagicMock()
        cap.read.return_value = (False, None)
        mock_cv2.VideoCapture.return_value = cap
        with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
             patch('cv.main._upload_results') as mock_upload, \
             patch('cv.main._update_meta'):
            cv_main.run('jobC', 'jobs/jobC/video.mp4', 'bucket', _base_cfg())
    mock_upload.assert_called_once()


def test_checkpoint_called_at_interval():
    import numpy as np
    with patch('cv.main.checkpoint') as mock_ckpt, \
         patch('cv.main.cv2') as mock_cv2, \
         patch('cv.main.YOLO') as mock_yolo, \
         patch('cv.main.sv'), patch('cv.main.boto3'):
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
        mock_cv2.cvtColor.return_value = np.zeros((100, 100), dtype=np.uint8)
        mock_cv2.CAP_PROP_FRAME_COUNT = 7
        mock_cv2.CAP_PROP_POS_FRAMES = 0
        cap.get.side_effect = lambda prop: 7 if prop == mock_cv2.CAP_PROP_FRAME_COUNT else 4

        yolo_result = MagicMock()
        yolo_result.boxes.xyxy.cpu().numpy.return_value = np.zeros((0, 4))
        yolo_result.boxes.cls.cpu().numpy.return_value = np.zeros(0)
        yolo_result.boxes.conf.cpu().numpy.return_value = np.zeros(0)
        mock_yolo.return_value.return_value = [yolo_result]

        cfg = _base_cfg()
        cfg['model']['batch_size'] = 1  # process each frame → checkpoint fires at idx=2
        with patch('cv.main._download_video', return_value='/tmp/fake.mp4'), \
             patch('cv.main._upload_results'), \
             patch('cv.main._update_meta'), \
             patch('cv.main.SceneValidator') as mock_sv:
            mock_sv.return_value.is_gameplay.return_value = True
            cv_main.run('jobD', 'jobs/jobD/video.mp4', 'bucket', cfg)

    assert mock_ckpt.save.called
