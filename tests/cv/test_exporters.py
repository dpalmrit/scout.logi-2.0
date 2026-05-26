import json
import os
import csv
import pytest
import numpy as np
import tempfile
from cv.types import PlayerStats, MatchStats
from cv import exporters


def _make_stats(low_confidence=False):
    p = PlayerStats(
        track_id=7, team='A',
        distance_m=1234.5, top_speed_kmh=28.3,
        velocity_zones={'walk': 10.0, 'jog': 20.0, 'run': 30.0, 'sprint': 5.0},
        sprint_count=3, sprint_distance_m=45.6,
        possession_frames=120,
        heatmap=np.ones((34, 52)),
        low_confidence=low_confidence,
    )
    return MatchStats(
        players={7: p},
        team_possession={'A': 0.6, 'B': 0.4},
        team_compactness={},
        defensive_line_height={},
        total_frames_tracked=2700,
        low_confidence_players=[7] if low_confidence else [],
    )


def test_players_csv_headers_and_row():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(), tmp)
        path = os.path.join(tmp, 'players.csv')
        assert os.path.exists(path)
        with open(path) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert len(rows) == 1
        assert rows[0]['track_id'] == '7'
        assert rows[0]['team'] == 'A'
        assert float(rows[0]['distance_m']) == pytest.approx(1234.5)


def test_match_summary_json_keys():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(), tmp)
        path = os.path.join(tmp, 'match_summary.json')
        assert os.path.exists(path)
        data = json.loads(open(path).read())
        assert 'players' in data
        assert 'team_possession' in data
        assert 'low_confidence_players' in data
        assert data['team_possession']['A'] == pytest.approx(0.6)


def test_events_csv_empty_when_no_sprints():
    stats = _make_stats()
    stats.players[7].sprint_count = 0
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(stats, tmp)
        path = os.path.join(tmp, 'events.csv')
        with open(path) as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 0


def test_heatmap_png_written():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(), tmp)
        png = os.path.join(tmp, 'heatmaps', '7.png')
        assert os.path.exists(png)


def test_low_confidence_in_summary():
    with tempfile.TemporaryDirectory() as tmp:
        exporters.write(_make_stats(low_confidence=True), tmp)
        data = json.loads(open(os.path.join(tmp, 'match_summary.json')).read())
        assert 7 in data['low_confidence_players']
