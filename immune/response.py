"""
Automatic response: like a fever or quarantine, the system isolates the
source of an infection. Here that means blocking the attacker's IP address.
"""


class Blocklist:
    # Start with nobody blocked.
    def __init__(self):
        self._ips = set()

    # Quarantine an IP address so its future events are dropped.
    def add(self, ip):
        self._ips.add(ip)

    # Is this IP address currently quarantined?
    def is_blocked(self, ip):
        return ip in self._ips

    # Lift every block ("Reset blocklist" button).
    def reset(self):
        self._ips.clear()

    # Sorted list of blocked IPs, for display.
    @property
    def ips(self):
        return sorted(self._ips)

    # Number of blocked IPs.
    def __len__(self):
        return len(self._ips)

