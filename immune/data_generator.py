"""
Simulated network traffic for the Digital Immune Shield.

Every network event has 4 features scaled between 0 and 1:
    login_rate, failed_ratio, bytes_out, connections

"Normal" events are the body's healthy cells ("self").
Attack events are the germs ("non-self").
"""

import numpy as np
import pandas as pd

# The 4 features every event carries, in a fixed order.
FEATURES = ["login_rate", "failed_ratio", "bytes_out", "connections"]

# Typical values of healthy traffic: low-to-medium, with small random variation.
NORMAL_PROFILE = {
    "mean": [0.20, 0.06, 0.30, 0.25],
    "std": [0.05, 0.02, 0.07, 0.06],
}

# Each attack has its own distinct "shape" in feature space.
ATTACK_PROFILES = {
    # High login rate, almost every login fails.
    "password_guessing": {
        "mean": [0.85, 0.90, 0.10, 0.30],
        "std": [0.06, 0.05, 0.04, 0.06],
    },
    # Huge amount of data sent out and many connections.
    "traffic_flood": {
        "mean": [0.20, 0.05, 0.92, 0.90],
        "std": [0.05, 0.02, 0.04, 0.05],
    },
    # Lots of connections opened, but almost no data sent.
    "port_scan": {
        "mean": [0.10, 0.05, 0.05, 0.92],
        "std": [0.04, 0.02, 0.03, 0.04],
    },
}

# Friendly names used in the dashboard.
ATTACK_NAMES = {
    "password_guessing": "Password guessing",
    "traffic_flood": "Traffic flood",
    "port_scan": "Port scan",
}


# Return the random generator to use: the one given, or a fresh unseeded one.
def _get_rng(rng):
    return rng if rng is not None else np.random.default_rng()


# Build a table of events around a mean value, with small random noise, kept inside 0..1.
def _make_events(rng, mean, std, n, ips, label):
    values = rng.normal(loc=mean, scale=std, size=(n, len(FEATURES)))
    values = np.clip(values, 0.0, 1.0)
    df = pd.DataFrame(values, columns=FEATURES)
    df["source_ip"] = ips
    df["label"] = label
    return df


# Create n healthy ("self") network events coming from ordinary office computers.
def generate_normal(n=500, rng=None):
    rng = _get_rng(rng)
    ips = [f"192.168.1.{i}" for i in rng.integers(2, 200, size=n)]
    return _make_events(
        rng, NORMAL_PROFILE["mean"], NORMAL_PROFILE["std"], n, ips, "normal"
    )


# Pick a made-up attacker address from outside the office network.
def random_attacker_ip(rng=None):
    rng = _get_rng(rng)
    return f"203.0.113.{int(rng.integers(1, 255))}"


# Create a batch of n attack events of one type, all sent from the same attacker IP.
def generate_attack(attack_type, n=20, attacker_ip=None, rng=None):
    if attack_type not in ATTACK_PROFILES:
        raise ValueError(f"Unknown attack type: {attack_type}")
    rng = _get_rng(rng)
    ip = attacker_ip or random_attacker_ip(rng)
    profile = ATTACK_PROFILES[attack_type]
    return _make_events(rng, profile["mean"], profile["std"], n, [ip] * n, attack_type)


# Pull out just the 4 numeric features as a numpy array (the only thing detectors see).
def features_of(df):
    return df[FEATURES].to_numpy(dtype=float)

