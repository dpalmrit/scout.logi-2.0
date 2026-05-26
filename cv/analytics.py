# cv/analytics.py
"""Per-player statistics: distance, speed zones, sprints, possession, heatmap."""
import math
import numpy as np
from collections import defaultdict
from cv.types import PlayerFrame, BallState, PlayerStats, MatchStats


class AnalyticsEngine:
    """
    Accumulates per-frame data and computes MatchStats on finalise().
    Call update() once per frame with all PlayerFrames for that frame.
    """

    def __init__(self, cfg: dict):
        self._cfg = cfg
        self._fps = cfg['fps_assumed']
        self._walk_ms = cfg['walk_kmh'] / 3.6
        self._jog_ms = cfg['jog_kmh'] / 3.6
        self._run_ms = cfg['run_kmh'] / 3.6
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
        self._frames: dict = defaultdict(int)
        self._team: dict = {}
        self._distance: dict = defaultdict(float)
        self._top_speed: dict = defaultdict(float)
        self._last_raw_pos: dict = {}   # raw position → distance/speed calculation
        self._last_ema: dict = {}       # EMA position → heatmap + possession proximity
        self._sprint_buf: dict = defaultdict(int)
        self._sprint_count: dict = defaultdict(int)
        self._sprint_dist: dict = defaultdict(float)
        self._in_sprint: dict = defaultdict(bool)
        self._possession: dict = defaultdict(int)
        self._poss_buf: dict = defaultdict(int)
        self._heatmap: dict = {}
        # Velocity zone accumulators (seconds per zone)
        self._zone_walk: dict = defaultdict(float)
        self._zone_jog: dict = defaultdict(float)
        self._zone_run: dict = defaultdict(float)
        self._zone_sprint: dict = defaultdict(float)
        # Team-level
        self._team_poss: dict = defaultdict(int)
        self._compactness: dict = defaultdict(list)
        self._def_line: dict = defaultdict(list)

    def update(self, frames: list, ball_states: list) -> None:
        """Process one frame's PlayerFrames and BallStates."""
        ball = ball_states[-1] if ball_states else None
        dt = 1.0 / self._fps  # seconds per frame

        for pf in frames:
            tid = pf.track_id
            self._team[tid] = pf.team
            self._frames[tid] += 1

            if not pf.homography_valid or math.isnan(pf.pitch_x):
                continue

            raw = np.array([pf.pitch_x, pf.pitch_y])

            # EMA position — used for heatmap cell assignment and possession proximity
            if tid not in self._last_ema:
                self._last_ema[tid] = raw.copy()
            ema = self._alpha * raw + (1 - self._alpha) * self._last_ema[tid]
            self._last_ema[tid] = ema

            # Distance + speed: computed from raw positions to avoid EMA lag
            if tid in self._last_raw_pos:
                d = math.hypot(raw[0] - self._last_raw_pos[tid][0],
                               raw[1] - self._last_raw_pos[tid][1])
                self._distance[tid] += d
                speed_ms = d * self._fps
                speed_kmh = speed_ms * 3.6
                self._top_speed[tid] = max(self._top_speed[tid], speed_kmh)

                # Velocity zone accumulation
                if speed_ms < self._walk_ms:
                    self._zone_walk[tid] += dt
                elif speed_ms < self._jog_ms:
                    self._zone_jog[tid] += dt
                elif speed_ms < self._run_ms:
                    self._zone_run[tid] += dt
                else:
                    self._zone_sprint[tid] += dt

                # Sprint detection (debounce)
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

            self._last_raw_pos[tid] = (raw[0], raw[1])

            # Heatmap — EMA position for noise-reduced density map
            if tid not in self._heatmap:
                self._heatmap[tid] = np.zeros((self._gh, self._gw))
            gx = int(np.clip(ema[0] / self._pw * self._gw, 0, self._gw - 1))
            gy = int(np.clip(ema[1] / self._pl * self._gh, 0, self._gh - 1))
            self._heatmap[tid][gy, gx] += 1

            # Possession — EMA position for smooth proximity check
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
            players[tid] = PlayerStats(
                track_id=tid,
                team=self._team.get(tid, 'A'),
                distance_m=round(self._distance[tid], 2),
                top_speed_kmh=round(self._top_speed[tid], 2),
                velocity_zones={
                    'walk': round(self._zone_walk[tid], 2),
                    'jog': round(self._zone_jog[tid], 2),
                    'run': round(self._zone_run[tid], 2),
                    'sprint': round(self._zone_sprint[tid], 2),
                },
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
