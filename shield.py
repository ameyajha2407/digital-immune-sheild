"""
The Digital Immune Shield: ties detectors, memory and blocklist together.

For every incoming event:
    1. Blocked IP?        -> drop it ("blocked")
    2. Memory match?      -> fast path ("caught by memory")
    3. Detector match?    -> slow path ("caught by detector"), then remember it
    4. Otherwise          -> let it through ("normal")
Any caught event gets its source IP blocked.
"""

import time
from datetime import datetime

import numpy as np
import pandas as pd

from .data_generator import (
    ATTACK_NAMES,
    FEATURES,
    features_of,
    generate_attack,
    generate_normal,
)
from .detector import NegativeSelectionDetector
from .memory import ImmuneMemory
from .response import Blocklist

# Possible outcomes for one event.
RESULT_NORMAL = "normal"
RESULT_DETECTOR = "caught by detector"
RESULT_MEMORY = "caught by memory"
RESULT_BLOCKED = "blocked"
CAUGHT = {RESULT_DETECTOR, RESULT_MEMORY}


# Current wall-clock time as a short readable string.
def _now():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


class DigitalImmuneShield:
    # Set up an untrained shield. A seed makes every run repeatable.
    def __init__(self, n_detectors=200, self_threshold=0.1, seed=None,
                 n_training=500, memory_radius=0.2):
        self.n_detectors = n_detectors
        self.self_threshold = self_threshold
        self.n_training = n_training
        self.rng = np.random.default_rng(seed)
        self.detector = NegativeSelectionDetector(n_detectors, self_threshold, rng=self.rng)
        self.memory = ImmuneMemory(memory_radius)
        self.blocklist = Blocklist()
        self.training_data = pd.DataFrame(columns=FEATURES)
        self.training_seconds = 0.0
        self.log = []  # one dict per processed event
        self.runs = []  # one dict per attack button press (for the memory demo)

    # True once the detectors have been trained.
    @property
    def is_trained(self):
        return self.detector.is_trained

    # Learn what "normal" looks like and build detectors by negative selection.
    def train(self):
        self.training_data = generate_normal(self.n_training, self.rng)
        start = time.perf_counter()
        self.detector.train(features_of(self.training_data))
        self.training_seconds = time.perf_counter() - start
        return self

    # Run one event through the immune pipeline and return what happened.
    def process_event(self, features, source_ip, label):
        start = time.perf_counter()
        result, comparisons, path_detail = RESULT_NORMAL, 0, ""

        if self.blocklist.is_blocked(source_ip):
            # Quarantined source: drop without inspection.
            result = RESULT_BLOCKED
        else:
            # Check memory first (fast path).
            cell, mem_comparisons = self.memory.recall(features)
            comparisons += mem_comparisons
            if cell is not None:
                result = RESULT_MEMORY
                path_detail = f"remembers {ATTACK_NAMES.get(cell.attack_type, cell.attack_type)}"
            else:
                # Full detector patrol (slow path).
                det = self.detector.detect(features)
                comparisons += det.comparisons
                if det.is_abnormal:
                    result = RESULT_DETECTOR
                    path_detail = f"detector #{det.detector_index} ({det.matches} reacted)"
                    self.memory.remember(features, label, _now())

            if result in CAUGHT:
                self.blocklist.add(source_ip)

        elapsed_ms = (time.perf_counter() - start) * 1000
        entry = {
            "time": _now(),
            "source_ip": source_ip,
            "label": label,
            "result": result,
            "comparisons": comparisons,
            "time_ms": round(elapsed_ms, 4),
            "detail": path_detail,
        }
        entry.update({f: float(v) for f, v in zip(FEATURES, features)})
        self.log.append(entry)
        return entry

    # Run a whole table of events through the pipeline, one by one.
    def process_batch(self, df):
        return [
            self.process_event(x, ip, label)
            for x, ip, label in zip(features_of(df), df["source_ip"], df["label"])
        ]

    # "Send normal traffic" button: n healthy events from office computers.
    def send_normal(self, n=50):
        return self.process_batch(generate_normal(n, self.rng))

    # Attack button: n attack events from a brand-new attacker IP.
    # Records how the first detection happened, for the memory demo.
    def run_attack(self, attack_type, n=20):
        entries = self.process_batch(generate_attack(attack_type, n, rng=self.rng))
        first = next((e for e in entries if e["result"] in CAUGHT), None)
        run_no = sum(r["attack_type"] == attack_type for r in self.runs) + 1
        self.runs.append({
            "attack_type": attack_type,
            "run": run_no,
            "source_ip": entries[0]["source_ip"],
            "path": first["result"] if first else "missed",
            "comparisons": first["comparisons"] if first else None,
            "time_ms": first["time_ms"] if first else None,
        })
        return entries

    # Table comparing the first run of each attack with its latest repeat.
    def memory_demo_table(self):
        rows = []
        for attack_type, name in ATTACK_NAMES.items():
            runs = [r for r in self.runs if r["attack_type"] == attack_type and r["comparisons"]]
            if len(runs) < 2:
                continue
            first, repeat = runs[0], runs[-1]
            speedup = first["comparisons"] / repeat["comparisons"]
            rows.append({
                "Attack": name,
                "First run: path": first["path"],
                "First run: comparisons": first["comparisons"],
                "First run: time (ms)": first["time_ms"],
                f"Repeat (run {repeat['run']}): path": repeat["path"],
                "Repeat: comparisons": repeat["comparisons"],
                "Repeat: time (ms)": repeat["time_ms"],
                "Fewer comparisons": f"{speedup:.0f}x",
            })
        return pd.DataFrame(rows)

    # The full event log as a table.
    def log_frame(self):
        return pd.DataFrame(self.log)

    # Headline numbers for the metric cards.
    def metrics(self):
        log = self.log
        attacks = [e for e in log if e["label"] != "normal"]
        normals = [e for e in log if e["label"] == "normal"]
        attacks_inspected = [e for e in attacks if e["result"] != RESULT_BLOCKED]
        normals_inspected = [e for e in normals if e["result"] != RESULT_BLOCKED]
        caught = [e for e in attacks if e["result"] in CAUGHT]
        false_alarms = [e for e in normals if e["result"] in CAUGHT]
        return {
            "detectors_created": len(self.detector.radii),
            "candidates_tried": self.detector.attempts,
            "candidates_rejected": self.detector.rejected,
            "training_seconds": round(self.training_seconds, 4),
            "events_processed": len(log),
            "attacks_caught": len(caught),
            "attacks_missed": sum(e["result"] == RESULT_NORMAL for e in attacks),
            "attack_events_blocked": sum(e["result"] == RESULT_BLOCKED for e in attacks),
            "memory_cells": len(self.memory),
            "blocked_ips": len(self.blocklist),
            # Share of inspected attack events that were flagged.
            "detection_rate": len(caught) / len(attacks_inspected) if attacks_inspected else None,
            # Share of inspected normal events wrongly flagged.
            "false_positive_rate": (
                len(false_alarms) / len(normals_inspected) if normals_inspected else None
            ),
        }

