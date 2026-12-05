"""
Negative Selection: the software version of T-cell training in the thymus.

1. Make random detectors (a center point + a radius) in the 4-feature space.
2. Throw away any detector that sits too close to a healthy ("self") event,
   because it would attack the body's own cells.
3. Keep the rest. Anything that later falls inside a surviving detector is
   "non-self", i.e. abnormal.
"""

import math
from dataclasses import dataclass

import numpy as np


# The answer the detectors give about one event.
@dataclass
class DetectionResult:
    is_abnormal: bool
    detector_index: int  # index of the strongest matching detector, -1 if none
    matches: int  # how many detectors reacted to the event
    comparisons: int  # how many detectors were checked


class NegativeSelectionDetector:
    # Store the training settings. Nothing is learned until train() is called.
    def __init__(self, n_detectors=200, self_threshold=0.1, max_attempts=50_000, rng=None):
        self.n_detectors = int(n_detectors)
        self.self_threshold = float(self_threshold)
        self.max_attempts = int(max_attempts)
        self.rng = rng if rng is not None else np.random.default_rng()
        self.centers = np.empty((0, 4))
        self.radii = np.empty(0)
        self.attempts = 0  # how many random candidates were tried
        self.rejected = 0  # how many candidates were deleted for attacking "self"

    # True once at least one detector has survived training.
    @property
    def is_trained(self):
        return len(self.radii) > 0

    # Thymus training: create random candidates and keep only those that leave "self" alone.
    def train(self, self_samples, batch_size=1000):
        self_samples = np.asarray(self_samples, dtype=float)
        n_features = self_samples.shape[1]
        kept_centers, kept_radii = [], []
        attempts = 0

        while len(kept_radii) < self.n_detectors and attempts < self.max_attempts:
            size = min(batch_size, self.max_attempts - attempts)
            candidates = self.rng.random((size, n_features))

            # Distance from every candidate to its nearest healthy sample.
            diffs = candidates[:, None, :] - self_samples[None, :, :]
            nearest = np.sqrt((diffs ** 2).sum(axis=2)).min(axis=1)

            for center, dist in zip(candidates, nearest):
                attempts += 1
                if dist > self.self_threshold:
                    # Survives: its reach stops just short of the nearest healthy event.
                    kept_centers.append(center)
                    kept_radii.append(dist - self.self_threshold)
                    if len(kept_radii) >= self.n_detectors:
                        break
                # Otherwise it is too close to "self" and is discarded.

        self.centers = np.array(kept_centers).reshape(-1, n_features)
        self.radii = np.array(kept_radii)
        self.attempts = attempts
        self.rejected = attempts - len(kept_radii)
        # Plain Python copies used by detect(), so each comparison is easy to follow.
        self._center_list = [tuple(c) for c in self.centers]
        self._radius_list = list(self.radii)
        return self

    # Patrol: every detector inspects the event; it is abnormal if it lands inside any detector.
    def detect(self, event):
        x = tuple(float(v) for v in event)
        best_index, best_margin, matches, comparisons = -1, 0.0, 0, 0

        for i, (center, radius) in enumerate(zip(self._center_list, self._radius_list)):
            comparisons += 1
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(x, center)))
            if dist < radius:
                matches += 1
                margin = radius - dist  # how deep inside the detector the event is
                if margin > best_margin:
                    best_index, best_margin = i, margin

        return DetectionResult(matches > 0, best_index, matches, comparisons)

    # Check many events at once (vectorised); returns True/False for each one.
    def detect_many(self, events):
        events = np.asarray(events, dtype=float)
        if not self.is_trained:
            return np.zeros(len(events), dtype=bool)
        diffs = events[:, None, :] - self.centers[None, :, :]
        dists = np.sqrt((diffs ** 2).sum(axis=2))
        return (dists < self.radii[None, :]).any(axis=1)

