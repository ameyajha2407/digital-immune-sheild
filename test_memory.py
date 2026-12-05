"""Tests for immune memory and the memory-first detection path."""

from immune.memory import ImmuneMemory
from immune.shield import RESULT_DETECTOR, RESULT_MEMORY, DigitalImmuneShield


# Empty memory recalls nothing and costs no comparisons.
def test_empty_memory():
    mem = ImmuneMemory()
    cell, comparisons = mem.recall([0.5, 0.5, 0.5, 0.5])
    assert cell is None and comparisons == 0


# A stored attack is recognised again when something similar arrives.
def test_remember_and_recall():
    mem = ImmuneMemory(match_radius=0.2)
    mem.remember([0.9, 0.9, 0.1, 0.3], "password_guessing", "12:00:00")
    cell, comparisons = mem.recall([0.88, 0.92, 0.12, 0.31])
    assert cell is not None
    assert cell.attack_type == "password_guessing"
    assert cell.first_seen == "12:00:00"
    assert comparisons == 1


# Something far away from every memory cell is not recalled; each cell costs 1 comparison.
def test_no_false_recall():
    mem = ImmuneMemory(match_radius=0.2)
    mem.remember([0.9, 0.9, 0.1, 0.3], "password_guessing", "t")
    mem.remember([0.2, 0.05, 0.9, 0.9], "traffic_flood", "t")
    cell, comparisons = mem.recall([0.2, 0.06, 0.3, 0.25])
    assert cell is None
    assert comparisons == 2


# Recall stops at the first matching cell.
def test_recall_stops_at_first_match():
    mem = ImmuneMemory(match_radius=0.2)
    mem.remember([0.9, 0.9, 0.1, 0.3], "password_guessing", "t")
    mem.remember([0.2, 0.05, 0.9, 0.9], "traffic_flood", "t")
    mem.remember([0.1, 0.05, 0.05, 0.9], "port_scan", "t")
    cell, comparisons = mem.recall([0.2, 0.05, 0.9, 0.9])
    assert cell.attack_type == "traffic_flood"
    assert comparisons == 2


# Reset clears all memory cells.
def test_reset():
    mem = ImmuneMemory()
    mem.remember([0.1, 0.1, 0.1, 0.1], "x", "t")
    mem.reset()
    assert len(mem) == 0


# Running the same attack twice: the repeat is caught by memory with fewer comparisons.
def test_repeat_attack_is_faster():
    shield = DigitalImmuneShield(seed=42).train()
    for attack in ["password_guessing", "traffic_flood", "port_scan"]:
        shield.run_attack(attack)
        shield.run_attack(attack)
        runs = [r for r in shield.runs if r["attack_type"] == attack]
        first, repeat = runs[0], runs[1]
        assert first["path"] == RESULT_DETECTOR
        assert repeat["path"] == RESULT_MEMORY
        assert repeat["comparisons"] < first["comparisons"]
    table = shield.memory_demo_table()
    assert len(table) == 3

