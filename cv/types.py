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
