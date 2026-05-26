import numpy as np
import pytest
from cv import team_classifier


def _solid_bgr_crop(b, g, r, size=20):
    """Return a solid-colour BGR crop."""
    crop = np.zeros((size, size, 3), dtype=np.uint8)
    crop[:, :] = [b, g, r]
    return crop


def _green_crop(size=20):
    """Pure pitch-green crop — should be masked out."""
    # HSV H≈60 (green), S=255, V=200 → BGR≈[0, 200, 0]
    crop = np.zeros((size, size, 3), dtype=np.uint8)
    crop[:, :] = [0, 200, 0]
    return crop


def test_two_colour_groups_separated():
    """Red crops and blue crops should land in different clusters."""
    red = _solid_bgr_crop(0, 0, 200)
    blue = _solid_bgr_crop(200, 0, 0)
    crops = {
        1: [red] * 5,
        2: [red] * 5,
        3: [blue] * 5,
        4: [blue] * 5,
        5: [blue] * 5,
    }
    result = team_classifier.classify(crops)
    # Tracks 1,2 should share a label; tracks 3,4,5 should share a different label
    assert result[1] == result[2]
    assert result[3] == result[4] == result[5]
    assert result[1] != result[3]


def test_returns_all_keys():
    red = _solid_bgr_crop(0, 0, 200)
    blue = _solid_bgr_crop(200, 0, 0)
    crops = {10: [red] * 5, 20: [blue] * 5, 30: [red] * 5,
             40: [blue] * 5, 50: [red] * 5}
    result = team_classifier.classify(crops)
    assert set(result.keys()) == {10, 20, 30, 40, 50}


def test_fallback_when_too_few_tracks():
    """Fewer tracks than n_clusters → all labelled 'A'."""
    red = _solid_bgr_crop(0, 0, 200)
    crops = {1: [red] * 3, 2: [red] * 3}
    result = team_classifier.classify(crops)
    assert all(v == 'A' for v in result.values())


def test_green_pixels_masked():
    """A crop that is entirely pitch-green should not crash and should be skipped."""
    green = _green_crop()
    red = _solid_bgr_crop(0, 0, 200)
    # 4 red tracks + 1 green-only (will have no valid HSV mean)
    crops = {1: [red]*5, 2: [red]*5, 3: [red]*5, 4: [red]*5, 5: [green]*5}
    # Should not raise; track 5 gets default label
    result = team_classifier.classify(crops)
    assert 5 in result
