# cv/homography.py
"""
RANSAC homography with EMA smoothing and rolling LK recompute guard.

Pitch-corner detection strategy (Phase 1 — fixed camera):
  Find the largest rectangular contour in the green-masked frame.
  Its 4 corners are mapped to the standard pitch boundary in metres:
    top-left     → (0, 0)
    top-right    → (68, 0)
    bottom-right → (68, 105)
    bottom-left  → (0, 105)
  findHomography() receives N matched (image_pt, pitch_pt) pairs.
  If < 4 corners detected → HomographyResult(valid=False).
"""
import cv2
import numpy as np
from collections import deque
from cv.types import HomographyResult

# Standard pitch boundary corners in metres (origin = top-left)
_PITCH_CORNERS_M = np.array([
    [0.0,   0.0],
    [68.0,  0.0],
    [68.0, 105.0],
    [0.0,  105.0],
], dtype=np.float32)


class HomographyEstimator:
    """
    Estimates homography from pitch-line keypoints in each frame.
    EMA-smoothed matrix; rolling LK shift buffer guards against spurious recomputes.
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

        # Detect pitch boundary corners (matched correspondences)
        src_pts = self._detect_pitch_corners(frame)
        if src_pts is None or len(src_pts) < 4:
            return HomographyResult(H=self._H_ema, valid=False, residual_px=999.0)

        # RANSAC findHomography — src and dst are matched N×1×2 arrays
        dst_pts = _PITCH_CORNERS_M.reshape(-1, 1, 2)
        H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, self._thresh)
        if H is None:
            return HomographyResult(H=self._H_ema, valid=False, residual_px=999.0)

        residual = self._compute_residual(H, src_pts, dst_pts, mask)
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
    def _detect_pitch_corners(frame: np.ndarray) -> np.ndarray | None:
        """
        Find the largest rectangular contour (pitch boundary) in the green-masked frame.
        Returns 4×1×2 float32 image corners ordered [TL, TR, BR, BL], or None.
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        green_mask = cv2.inRange(hsv, (35, 40, 40), (85, 255, 255))
        # Dilate to close small gaps in pitch lines
        kernel = np.ones((5, 5), np.uint8)
        green_dilated = cv2.dilate(green_mask, kernel, iterations=2)
        # Invert: pitch lines and non-green regions are white
        non_green = cv2.bitwise_not(green_dilated)
        contours, _ = cv2.findContours(non_green, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None

        # Largest contour (pitch boundary)
        largest = max(contours, key=cv2.contourArea)
        h, w = frame.shape[:2]
        area = cv2.contourArea(largest)
        # Too small or fills the entire frame (frame boundary artefact)
        if area < h * w * 0.1 or area > h * w * 0.95:
            return None

        hull = cv2.convexHull(largest)
        peri = cv2.arcLength(hull, True)
        approx = cv2.approxPolyDP(hull, 0.02 * peri, True)
        if len(approx) < 4:
            return None

        # Order corners: top-left, top-right, bottom-right, bottom-left
        pts = approx.reshape(-1, 2).astype(np.float32)
        ordered = _order_corners(pts)
        return ordered.reshape(-1, 1, 2)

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
    def _compute_residual(H, src, dst, mask) -> float:
        if mask is None or mask.sum() == 0:
            return 999.0
        src_m = src[mask.flatten() == 1].reshape(-1, 1, 2)
        dst_m = dst[mask.flatten() == 1].reshape(-1, 1, 2)
        projected = cv2.perspectiveTransform(src_m.astype(np.float32), H)
        errs = np.linalg.norm(projected.reshape(-1, 2) - dst_m.reshape(-1, 2), axis=1)
        return float(errs.mean()) if len(errs) else 999.0


def _order_corners(pts: np.ndarray) -> np.ndarray:
    """Order N points as [top-left, top-right, bottom-right, bottom-left]."""
    # Use the 4 extreme points if more than 4
    if len(pts) > 4:
        hull_idx = cv2.convexHull(pts.astype(np.float32), returnPoints=False)
        pts = pts[hull_idx.flatten()]
    rect = np.zeros((4, 2), dtype=np.float32)
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]   # top-left: smallest x+y
    rect[2] = pts[np.argmax(s)]   # bottom-right: largest x+y
    diff = np.diff(pts, axis=1).flatten() if pts.ndim == 2 else np.diff(pts, axis=1)
    diff = pts[:, 1] - pts[:, 0]
    rect[1] = pts[np.argmin(diff)]  # top-right: smallest y-x
    rect[3] = pts[np.argmax(diff)]  # bottom-left: largest y-x
    return rect
