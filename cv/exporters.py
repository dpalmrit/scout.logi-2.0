# cv/exporters.py
"""Write pipeline output: CSVs, match_summary.json, heatmap PNGs."""
import csv
import json
import os
import numpy as np
from PIL import Image
from cv.types import MatchStats


_PLAYERS_HEADERS = [
    'track_id', 'team', 'distance_m', 'top_speed_kmh',
    'sprint_count', 'sprint_distance_m', 'possession_frames',
    'walk_s', 'jog_s', 'run_s', 'sprint_s', 'low_confidence',
]

_EVENTS_HEADERS = [
    'track_id', 'team', 'event_type', 'sprint_count', 'sprint_distance_m',
]


def write(stats: MatchStats, output_dir: str) -> None:
    """Write all output files to output_dir."""
    os.makedirs(output_dir, exist_ok=True)
    _write_players_csv(stats, output_dir)
    _write_events_csv(stats, output_dir)
    _write_match_summary(stats, output_dir)
    _write_heatmaps(stats, output_dir)


def _write_players_csv(stats: MatchStats, d: str) -> None:
    with open(os.path.join(d, 'players.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=_PLAYERS_HEADERS)
        w.writeheader()
        for tid, p in stats.players.items():
            w.writerow({
                'track_id': tid,
                'team': p.team,
                'distance_m': p.distance_m,
                'top_speed_kmh': p.top_speed_kmh,
                'sprint_count': p.sprint_count,
                'sprint_distance_m': p.sprint_distance_m,
                'possession_frames': p.possession_frames,
                'walk_s': p.velocity_zones.get('walk', 0),
                'jog_s': p.velocity_zones.get('jog', 0),
                'run_s': p.velocity_zones.get('run', 0),
                'sprint_s': p.velocity_zones.get('sprint', 0),
                'low_confidence': p.low_confidence,
            })


def _write_events_csv(stats: MatchStats, d: str) -> None:
    with open(os.path.join(d, 'events.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=_EVENTS_HEADERS)
        w.writeheader()
        for tid, p in stats.players.items():
            if p.sprint_count > 0:
                w.writerow({
                    'track_id': tid,
                    'team': p.team,
                    'event_type': 'sprint_summary',
                    'sprint_count': p.sprint_count,
                    'sprint_distance_m': p.sprint_distance_m,
                })


def _write_match_summary(stats: MatchStats, d: str) -> None:
    summary = {
        'total_frames_tracked': stats.total_frames_tracked,
        'team_possession': stats.team_possession,
        'low_confidence_players': stats.low_confidence_players,
        'players': {
            str(tid): {
                'team': p.team,
                'distance_m': p.distance_m,
                'top_speed_kmh': p.top_speed_kmh,
                'sprint_count': p.sprint_count,
                'possession_frames': p.possession_frames,
                'low_confidence': p.low_confidence,
            }
            for tid, p in stats.players.items()
        },
    }
    with open(os.path.join(d, 'match_summary.json'), 'w') as f:
        json.dump(summary, f, indent=2)


def _write_heatmaps(stats: MatchStats, d: str) -> None:
    hmap_dir = os.path.join(d, 'heatmaps')
    os.makedirs(hmap_dir, exist_ok=True)
    for tid, p in stats.players.items():
        grid = p.heatmap
        if grid.max() > 0:
            norm = (grid / grid.max() * 255).astype(np.uint8)
        else:
            norm = grid.astype(np.uint8)
        img = Image.fromarray(norm, mode='L')
        img.save(os.path.join(hmap_dir, f'{tid}.png'))
