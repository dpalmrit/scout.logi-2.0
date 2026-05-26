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
