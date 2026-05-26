# cv/team_classifier.py
"""HSV KMeans n=5 team classification with pitch-green masking.

IMPORTANT: classify() must receive crops from ALL active tracks simultaneously.
Do NOT call with a single-track dict — KMeans requires comparative samples
across all teams to assign cluster labels meaningfully.
"""
import cv2
import numpy as np
from sklearn.cluster import KMeans
from typing import Dict, List, Optional

LABELS = ['A', 'B', 'GK_A', 'GK_B', 'REF']

# Referee HSV priors: black, yellow, fluorescent-green
_REF_PRIORS = np.array([
    [0,   0,  20],   # black
    [30, 255, 220],  # yellow
    [75, 200, 200],  # fluorescent green
], dtype=np.float32)


def _mean_hsv(crop: np.ndarray, h_low=35, h_high=85, s_min=40) -> Optional[np.ndarray]:
    """Return mean HSV of non-pitch-green pixels; None if fewer than 10 remain."""
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s = hsv[:, :, 0], hsv[:, :, 1]
    pitch = (h >= h_low) & (h <= h_high) & (s > s_min)
    valid = hsv[~pitch]
    if len(valid) < 10:
        return None
    return valid.mean(axis=0)


def classify(
    crops_by_id: Dict[int, List[np.ndarray]],
    n_clusters: int = 5,
) -> Dict[int, str]:
    """
    Classify each track_id into {A, B, GK_A, GK_B, REF}.

    crops_by_id: accumulated BGR crops over the last temporal_vote_frames,
                 keyed by track_id. Must include ALL active tracks.
    Returns:    {track_id: label_string}
    """
    track_ids = list(crops_by_id.keys())
    means, valid_ids = [], []

    for tid in track_ids:
        hsv_list = [_mean_hsv(c) for c in crops_by_id[tid] if c is not None]
        hsv_list = [m for m in hsv_list if m is not None]
        if hsv_list:
            means.append(np.mean(hsv_list, axis=0))
            valid_ids.append(tid)

    if len(valid_ids) < n_clusters:
        return {tid: 'A' for tid in track_ids}

    X = np.array(means, dtype=np.float32)

    # Build KMeans init: referee priors + data-sampled centres
    n_ref = min(len(_REF_PRIORS), n_clusters - 2)
    n_data = n_clusters - n_ref
    rng = np.random.default_rng(42)
    data_idx = rng.choice(len(X), size=n_data, replace=False)
    init_centers = np.vstack([_REF_PRIORS[:n_ref], X[data_idx]])

    km = KMeans(n_clusters=n_clusters, init=init_centers, n_init=1, random_state=42)
    cluster_labels = km.fit_predict(X)

    result = {tid: LABELS[cluster_labels[i]] for i, tid in enumerate(valid_ids)}
    # Tracks with no valid HSV mean fall back to 'A'
    for tid in track_ids:
        result.setdefault(tid, 'A')
    return result
