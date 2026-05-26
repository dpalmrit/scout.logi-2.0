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
