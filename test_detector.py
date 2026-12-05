"""Tests for negative selection training and detection."""

import time

import numpy as np
import pytest

from immune.data_generator import (
    ATTACK_PROFILES,
    features_of,
    generate_attack,
    generate_normal,
)
from immune.detector import NegativeSelectionDetector


# A detector trained once with default settings and a fixed seed, shared by the tests.
@pytest.fixture(scope="module")
def trained():
    rng = np.random.default_rng(42)
    self_data = features_of(generate_normal(500, rng))
    start = time.perf_counter()
    det = NegativeSelectionDetector(rng=rng).train(self_data)
    seconds = time.perf_counter() - start
    return det, self_data, rng, seconds


# Training builds the requested number of detectors, quickly.
def test_training_creates_detectors_fast(trained):
    det, _, _, seconds = trained
    assert len(det.radii) == 200
    assert det.attempts <= 50_000
    assert seconds < 5


# Self-tolerance: no detector reacts to any healthy training sample.
def test_self_tolerance(trained):
    det, self_data, _, _ = trained
    assert not det.detect_many(self_data).any()
    for x in self_data[:50]:
        assert not det.detect(x).is_abnormal


# Every detector's reach stops at least self_threshold away from all healthy samples.
def test_radius_respects_threshold(trained):
    det, self_data, _, _ = trained
    dists = np.sqrt(((det.centers[:, None, :] - self_data[None, :, :]) ** 2).sum(axis=2))
    assert (dists.min(axis=1) - det.radii >= det.self_threshold - 1e-9).all()


# Each attack type is detected at least 90% of the time.
@pytest.mark.parametrize("attack_type", list(ATTACK_PROFILES))
def test_detection_rate_per_attack(trained, attack_type):
    det, _, rng, _ = trained
    attacks = features_of(generate_attack(attack_type, 300, rng=rng))
    assert det.detect_many(attacks).mean() >= 0.90


# Fresh normal traffic is wrongly flagged 10% of the time or less.
def test_false_positive_rate(trained):
    det, _, rng, _ = trained
    fresh = features_of(generate_normal(1000, rng))
    assert det.detect_many(fresh).mean() <= 0.10


# detect() reports a matching detector and checks every detector (full patrol).
def test_detect_reports_match_and_comparisons(trained):
    det, _, rng, _ = trained
    x = features_of(generate_attack("password_guessing", 1, rng=rng))[0]
    res = det.detect(x)
    assert res.is_abnormal
    assert 0 <= res.detector_index < len(det.radii)
    assert res.matches >= 1
    assert res.comparisons == len(det.radii)


# The slow loop and the fast vectorised check always agree.
def test_detect_and_detect_many_agree(trained):
    det, _, rng, _ = trained
    mixed = np.vstack([
        features_of(generate_normal(30, rng)),
        features_of(generate_attack("port_scan", 30, rng=rng)),
    ])
    fast = det.detect_many(mixed)
    slow = np.array([det.detect(x).is_abnormal for x in mixed])
    assert (fast == slow).all()


# The attempts limit stops training even if the detector target can't be reached.
def test_max_attempts_limit():
    rng = np.random.default_rng(0)
    self_data = features_of(generate_normal(500, rng))
    det = NegativeSelectionDetector(n_detectors=10_000, max_attempts=300, rng=rng)
    det.train(self_data)
    assert det.attempts == 300
    assert len(det.radii) < 10_000


# Same seed gives exactly the same detectors (repeatable demo).
def test_fixed_seed_is_repeatable():
    def build():
        rng = np.random.default_rng(7)
        return NegativeSelectionDetector(rng=rng).train(features_of(generate_normal(500, rng)))

    a, b = build(), build()
    assert np.array_equal(a.centers, b.centers)
    assert np.array_equal(a.radii, b.radii)

