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
    """Synthetic pitch frame: green background with white boundary rectangle."""
    frame = np.full((h, w, 3), (60, 180, 40), dtype=np.uint8)  # BGR green
    cv2.rectangle(frame, (80, 60), (w - 80, h - 60), (255, 255, 255), 4)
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
