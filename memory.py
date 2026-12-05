"""
Immune memory: once an attack has been beaten, the body keeps memory cells
so the same germ is recognised almost instantly next time.

Here a memory cell is simply the feature vector of a detected attack.
New events are compared to memory cells FIRST (one comparison per cell),
which is much cheaper than asking every detector.
"""

import math
from dataclasses import dataclass


# One remembered attack.
@dataclass
class MemoryCell:
    vector: tuple
    attack_type: str  # for display only, never used to make a decision
    first_seen: str


class ImmuneMemory:
    # match_radius = how close a new event must be to a memory cell to count as "the same germ".
    def __init__(self, match_radius=0.2):
        self.match_radius = float(match_radius)
        self.cells = []

    # Number of memory cells stored.
    def __len__(self):
        return len(self.cells)

    # Fast path: compare the event to each memory cell; stop at the first match.
    # Returns (matching cell or None, number of comparisons made).
    def recall(self, event):
        x = tuple(float(v) for v in event)
        comparisons = 0
        for cell in self.cells:
            comparisons += 1
            dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(x, cell.vector)))
            if dist <= self.match_radius:
                return cell, comparisons
        return None, comparisons

    # Store a newly detected attack as a memory cell.
    def remember(self, event, attack_type, when):
        cell = MemoryCell(tuple(float(v) for v in event), attack_type, when)
        self.cells.append(cell)
        return cell

    # Forget everything.
    def reset(self):
        self.cells = []

