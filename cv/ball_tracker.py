# cv/ball_tracker.py
"""Kalman-filter ball tracker with interpolation and velocity guards."""
import math
import numpy as np
from cv.types import BallState


class BallTracker:
    """
    Constant-velocity Kalman filter on (x, y).
    State vector: [x, y, vx, vy]
    All timestamps are PTS from ffprobe — never frame_idx / fps.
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
            return BallState(x=x, y=y, vx=0, vy=0, pts=pts,
                             confidence=1.0, interpolated=False,
                             in_flight=False)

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
