# 🛡️ Digital Immune Shield

An **Artificial Immune System (AIS)** prototype for cybersecurity, built for the course *Biology for Engineers*.
It protects a simulated network the way your immune system protects your body. It learns what "normal" traffic looks like, builds detectors that react only to abnormal traffic, remembers attacks, and blocks attackers.

## Setup and run

Requires Python 3.10+.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Run the tests:

```bash
pytest
```

## Demo script (5 minutes)

1. Click **Train immune system** in the sidebar: "It just learned what normal looks like."
2. Click **Send normal traffic**. Green dots appear and nothing is flagged.
3. Click **Password guessing**. A red dot appears, the attacker IP is blocked, and the rest of its events are dropped.
4. Click **Password guessing** again. This attack comes from a *new* attacker IP. The memory panel shows it was caught with 1 comparison instead of 200: "caught faster because it remembered."
5. Click **Traffic flood** and **Port scan** to show it handles different attacks.
6. Close with the analogy: body = network, germs = hackers, memory cells = attack history.

Keep **Use fixed random seed** ticked so the demo behaves the same every time.
To show **missed attacks (orange)**, lower the detector count to about 10 and retrain.

## How the immune system analogy maps to the code

| Immune system | In the code |
|---|---|
| Healthy body cells ("self") | Normal events from `generate_normal()` in `immune/data_generator.py` |
| Germs / pathogens | `generate_attack()`: password guessing, traffic flood, port scan |
| T-cells | Detectors: a center point plus a radius in the 4-feature space (`immune/detector.py`) |
| Thymus training | `NegativeSelectionDetector.train()`: random candidate detectors are created, and any that sit within `self_threshold` of a normal event are deleted. Survivors get radius = distance to nearest normal event − `self_threshold`, so they can never touch healthy traffic. |
| T-cell patrol | `detect()`: every detector inspects the event (200 comparisons). It is abnormal if it falls inside at least one detector. |
| Memory cells | `ImmuneMemory` in `immune/memory.py`: detected attacks are stored and checked **first** (1 comparison per cell), so repeat attacks skip the full patrol. |
| Fever / quarantine | `Blocklist` in `immune/response.py`: the attacker's IP is blocked and its later events are dropped. |

`immune/shield.py` connects the pieces in this order: **blocklist → memory → detectors → block on detection**.

Each event has 4 features scaled 0–1: `login_rate`, `failed_ratio`, `bytes_out`, `connections`. Each event also has a `source_ip` and a `label`. The label is used only for scoring and display and is never given to the detectors.

## Project structure

```
app.py                 # Streamlit dashboard
immune/
  data_generator.py    # normal traffic + 3 attack simulators
  detector.py          # negative selection training + detection
  memory.py            # memory cells (fast path)
  response.py          # blocklist logic
  shield.py            # pipeline that ties the modules together
tests/                 # pytest unit tests
```

## Notes on the metrics

- **Detection rate**: share of *inspected* attack events that were flagged. Events dropped by the blocklist are counted separately.
- **False positive rate**: share of inspected normal events wrongly flagged. These show as purple on the chart.
- **CSV export**: the buttons at the bottom download `event_log.csv` and `metrics.csv` for the report.

