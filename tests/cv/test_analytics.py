import math
import pytest
from cv.types import PlayerFrame, BallState
from cv.analytics import AnalyticsEngine


CFG = {
    'walk_kmh': 7.0,
    'jog_kmh': 14.0,
    'run_kmh': 21.0,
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
    """Player moves 1 m/frame for 10 frames → distance ≈ 9 m (9 intervals between 10 pts)."""
    eng = AnalyticsEngine(CFG)
    for i in range(10):
        frame = [_pf(1, 'A', float(i), 0.0, i * _DT)]
        ball = [_bs(i * _DT)]
        eng.update(frame, ball)
    stats = eng.finalise()
    assert abs(stats.players[1].distance_m - 9.0) < 0.5


def test_sprint_requires_debounce():
    """Sprint debounce=3 means 3 consecutive fast intervals required.
    3 positions → 2 intervals → sprint_buf max=2 → 0 sprints.
    4 positions → 3 intervals → sprint_buf=3 → 1 sprint.
    """
    # sprint_kmh=21; at 25fps, 21/3.6/25 = 0.233 m/frame
    fast_dist = 21.0 / 3.6 / 25.0 + 0.1  # slightly above threshold

    # 3 positions = 2 speed measurements = sprint_buf max 2 < 3 → 0 sprints
    eng_short = AnalyticsEngine(CFG)
    for i in range(3):
        eng_short.update([_pf(1, 'A', i * fast_dist, 0, i * _DT)], [_bs(i * _DT)])
    assert eng_short.finalise().players[1].sprint_count == 0

    # 4 positions = 3 speed measurements = sprint_buf reaches 3 → 1 sprint
    eng_full = AnalyticsEngine(CFG)
    for i in range(4):
        eng_full.update([_pf(1, 'A', i * fast_dist, 0, i * _DT)], [_bs(i * _DT)])
    assert eng_full.finalise().players[1].sprint_count == 1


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
