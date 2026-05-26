import pytest
from cv.ball_tracker import BallTracker


CFG = {
    'kalman_process_noise': 0.1,
    'kalman_measurement_noise': 1.0,
    'max_interpolation_frames': 5,
    'id_switch_guard_kmh': 42.0,
    'possession_null_kmh': 30.0,
    'fps_assumed': 25.0,
}


def test_initialise_on_first_detection():
    tracker = BallTracker(CFG)
    state = tracker.update(x=100.0, y=50.0, pts=0.04, detected=True)
    assert abs(state.x - 100.0) < 1.0
    assert abs(state.y - 50.0) < 1.0
    assert not state.interpolated
    assert state.confidence > 0


def test_interpolation_within_window():
    tracker = BallTracker(CFG)
    tracker.update(x=100.0, y=50.0, pts=0.0, detected=True)
    state = tracker.update(x=0, y=0, pts=0.04, detected=False)
    assert state.interpolated is True
    assert state.confidence > 0


def test_confidence_zero_beyond_window():
    tracker = BallTracker(CFG)
    tracker.update(x=100.0, y=50.0, pts=0.0, detected=True)
    state = None
    for i in range(CFG['max_interpolation_frames'] + 2):
        state = tracker.update(x=0, y=0, pts=(i+1)*0.04, detected=False)
    assert state.confidence == 0.0


def test_teleport_detection_rejected():
    """Detection implying >42 km/h from last position is ignored."""
    tracker = BallTracker(CFG)
    tracker.update(x=0.0, y=0.0, pts=0.0, detected=True)
    # 42 km/h = 11.67 m/s; at 25fps that's ~0.47 m/frame
    # Place ball 100m away in one frame — clearly a teleport
    state = tracker.update(x=100.0, y=0.0, pts=0.04, detected=True)
    assert state.interpolated is True  # teleport rejected → treated as miss


def test_in_flight_when_fast():
    """Ball moving faster than possession_null_kmh sets in_flight=True."""
    tracker = BallTracker(CFG)
    # 36 km/h = 10 m/s; at 25fps = 0.4 m/frame — above null_kmh (30) and below guard (42)
    # Need 3 detections so Kalman velocity state builds up enough to cross 30 km/h
    tracker.update(x=0.0, y=0.0, pts=0.00, detected=True)
    tracker.update(x=0.4, y=0.0, pts=0.04, detected=True)
    state = tracker.update(x=0.8, y=0.0, pts=0.08, detected=True)
    # After 3 consistent detections, Kalman vx should reflect ~36 km/h → in_flight
    assert state.in_flight is True
