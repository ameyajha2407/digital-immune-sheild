"""Tests for the automatic response (blocklist)."""

from immune.data_generator import generate_attack
from immune.response import Blocklist
from immune.shield import CAUGHT, RESULT_BLOCKED, DigitalImmuneShield


# Adding, checking and listing blocked IPs.
def test_add_and_check():
    bl = Blocklist()
    assert not bl.is_blocked("203.0.113.5")
    bl.add("203.0.113.5")
    bl.add("203.0.113.5")  # adding twice keeps one entry
    assert bl.is_blocked("203.0.113.5")
    assert len(bl) == 1
    assert bl.ips == ["203.0.113.5"]


# Reset lifts every block.
def test_reset():
    bl = Blocklist()
    bl.add("1.2.3.4")
    bl.add("5.6.7.8")
    bl.reset()
    assert len(bl) == 0
    assert not bl.is_blocked("1.2.3.4")


# A detected attacker is blocked, and its later events are dropped.
def test_attacker_blocked_and_dropped():
    shield = DigitalImmuneShield(seed=1).train()
    entries = shield.run_attack("password_guessing", n=20)
    ip = entries[0]["source_ip"]
    assert entries[0]["result"] in CAUGHT
    assert shield.blocklist.is_blocked(ip)
    assert all(e["result"] == RESULT_BLOCKED for e in entries[1:])

    # Even a harmless-looking event from that IP is dropped now.
    later = shield.process_event([0.2, 0.06, 0.3, 0.25], ip, "normal")
    assert later["result"] == RESULT_BLOCKED


# After resetting the blocklist the same attacker is inspected again (and caught by memory).
def test_reset_allows_inspection_again():
    shield = DigitalImmuneShield(seed=2).train()
    df = generate_attack("port_scan", n=5, attacker_ip="203.0.113.9", rng=shield.rng)
    shield.process_batch(df)
    shield.blocklist.reset()
    again = shield.process_batch(df)
    assert again[0]["result"] == "caught by memory"


# Normal traffic is mostly left alone, so few office IPs get blocked.
def test_normal_traffic_not_blocked():
    shield = DigitalImmuneShield(seed=3).train()
    entries = shield.send_normal(200)
    flagged = sum(e["result"] in CAUGHT for e in entries)
    assert flagged / len(entries) <= 0.10
    assert shield.metrics()["false_positive_rate"] <= 0.10

