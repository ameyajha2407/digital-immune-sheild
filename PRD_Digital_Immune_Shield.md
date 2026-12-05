# PRD: Digital Immune Shield

An Artificial Immune System (AIS) prototype for cybersecurity

Version 1.0 | Prototype | Python only

---

## 1. Overview

**Digital Immune Shield** is a small Python application that protects a simulated network the way the human immune system protects the body. It learns what "normal" network activity looks like, creates detectors that react only to abnormal activity, flags attacks, remembers them, and blocks the attacker.

This is a college prototype for the course *Biology for Engineers*. The topic is **Artificial Immune Systems (AIS) for Cybersecurity**, which sits at the intersection of biology and AI and is not covered in the syllabus.

## 2. Goals

1. Demonstrate the real AIS method called **Negative Selection** in a working app.
2. Show visually that the system learns normal behavior and catches attacks.
3. Show **immune memory**: a repeated attack is caught faster than the first time.
4. Be simple enough to explain in a 5-minute presentation demo.

## 3. Non-Goals

- No real network traffic capture or real attack tools. All data is simulated.
- No user login, database, or cloud deployment.
- No deep learning models. The detection logic is the immune-system algorithm itself.

## 4. Target Users

- Primary: the student presenting the prototype to professors and classmates.
- Audience: non-experts who should understand the demo without security knowledge.

## 5. Biology to Software Mapping

| Immune system | In the prototype |
|---|---|
| Healthy body cells ("self") | Normal network events |
| Germs / pathogens | Simulated attacks |
| Immune cells (T-cells) | Detectors (a point plus a radius in feature space) |
| Thymus training (kills cells that attack self) | Negative selection (delete detectors that match normal events) |
| Memory cells | Saved attack signatures for instant recognition |
| Fever / quarantine response | Automatic blocking of the attacker's IP |

## 6. Tech Stack and Constraints

- **Language:** Python 3.10+ only.
- **Libraries:** `numpy`, `pandas`, `streamlit` (its built-in `altair` is used for charts), `pytest` for tests.
- No other languages. No external APIs. No internet needed to run.
- Must run locally with: `streamlit run app.py`

## 7. Data Model

Each network event has 4 features, all scaled between 0 and 1:

| Feature | Meaning |
|---|---|
| `login_rate` | Logins per minute |
| `failed_ratio` | Fraction of logins that failed |
| `bytes_out` | Data sent out |
| `connections` | Number of connections opened |

Each event also carries a fake `source_ip` (for example `192.168.1.x`) and a `label` (`normal` or an attack type), used only for scoring accuracy and never shown to the detector.

## 8. Functional Requirements

### FR1. Normal traffic generator
- Generates realistic normal events with small random variation around typical values.
- Normal values stay in a low-to-medium range (for example `failed_ratio` around 0.02 to 0.1).
- Configurable number of samples (default 500).

### FR2. Attack simulators
Three attack types, each with a distinct pattern:

| Attack | Pattern |
|---|---|
| Password guessing | High `login_rate`, very high `failed_ratio` |
| Traffic flood | Very high `bytes_out` and `connections` |
| Port scan | Very high `connections`, low `bytes_out` |

Each simulator produces a batch of events from a chosen attacker IP.

### FR3. Negative selection training
- Take the normal ("self") samples as training data.
- Generate random candidate detectors (random center point in the 4-feature space).
- For each candidate, compute the distance to the nearest normal sample.
- **Discard** the candidate if it is closer than the `self_threshold` (it would attack a healthy event).
- **Keep** the candidate otherwise, with radius = distance to nearest normal sample minus `self_threshold`.
- Continue until the target number of detectors is reached (default 200) or a maximum attempts limit is hit (default 50,000).
- Settings must be adjustable in the UI: number of detectors, self threshold.

### FR4. Detection
- An event is flagged as **abnormal** if it lies inside the radius of at least one detector.
- Return which detector matched and how many comparisons were needed.

### FR5. Immune memory
- When an attack is detected, store its feature vector as a **memory cell** with the attack type and the first detection time.
- On every new event, **check memory first**. If it is within a small distance of a memory cell, flag it immediately as a "memory hit" using 1 comparison per memory cell, not the full detector scan.
- Track and display: first-time detection (slow path) vs repeat detection (fast path), measured in number of comparisons and in milliseconds.

### FR6. Automatic response
- When an event is flagged, add its `source_ip` to a **blocklist**.
- Events from a blocked IP are dropped immediately and logged as "blocked".
- A "Reset blocklist" button clears it.

### FR7. Dashboard (Streamlit)
The app has one main page with these parts:

1. **Sidebar:** sliders for detector count and self threshold, a "Train immune system" button, and a "Reset everything" button.
2. **Attack buttons:** "Password guessing", "Traffic flood", "Port scan", and "Send normal traffic".
3. **Live scatter chart:** normal events in **green**, caught attacks in **red**, missed attacks in **orange**. Use 2 selectable features for the axes.
4. **Metric cards:** detectors created, attacks caught, memory cells stored, blocked IPs, detection rate, false positive rate.
5. **Memory demo panel:** after the same attack is run twice, show a small table comparing first vs repeat detection (comparisons and time).
6. **Event log table:** last 50 events with time, source IP, label, result (normal, caught by detector, caught by memory, blocked).
7. **Plain-English explainer box:** 3 to 4 lines explaining the immune system analogy for the audience.

### FR8. Export
- A button to download the event log and metrics as CSV, to be used in the report.

## 9. Non-Functional Requirements

- Training with default settings completes in under 5 seconds.
- Each button action updates the dashboard in under 1 second.
- Code is readable, with a short comment above every function explaining it in plain language.
- Fixed random seed option so the demo is repeatable.

## 10. Suggested Project Structure

```
digital-immune-shield/
├── app.py                 # Streamlit dashboard
├── immune/
│   ├── __init__.py
│   ├── data_generator.py  # normal traffic + 3 attack simulators
│   ├── detector.py        # negative selection training + detection
│   ├── memory.py          # memory cells (fast path)
│   └── response.py        # blocklist logic
├── tests/
│   ├── test_detector.py
│   ├── test_memory.py
│   └── test_response.py
├── requirements.txt
└── README.md
```

## 11. Build Order for the Agent

Build in this order and verify each step before moving on:

1. `data_generator.py` with normal and attack simulators.
2. `detector.py` with negative selection and detection. Add tests.
3. `memory.py` and the memory-first detection path. Add tests.
4. `response.py` with the blocklist. Add tests.
5. `app.py` dashboard wired to the modules above.
6. CSV export, explainer box, and README with run instructions.

## 12. Acceptance Criteria

The prototype is done when all of these are true:

- [ ] `pip install -r requirements.txt` then `streamlit run app.py` starts the app with no errors.
- [ ] After training, none of the detectors match a normal training sample (self-tolerance holds).
- [ ] Each of the 3 attack types is detected with a detection rate of **90% or higher** using default settings.
- [ ] False positive rate on fresh normal traffic is **10% or lower** using default settings.
- [ ] Running the same attack twice shows the second detection using fewer comparisons than the first.
- [ ] Detected attackers are blocked, and their later events are dropped.
- [ ] The scatter chart shows green, red, and orange points correctly.
- [ ] All unit tests pass with `pytest`.
- [ ] CSV export downloads a valid file.

## 13. Demo Script (for the presentation)

1. Open the app and click **Train immune system**. Say: "It just learned what normal looks like."
2. Click **Send normal traffic**. Green dots appear and nothing is flagged.
3. Click **Password guessing**. Red dots appear and the attacker IP is blocked.
4. Click **Password guessing** again. Show the memory panel: "caught faster because it remembered."
5. Click **Traffic flood** and **Port scan** to show it handles different attacks.
6. Close with the analogy: body = network, germs = hackers, memory cells = attack history.

## 14. Optional Stretch Goals (only after all acceptance criteria pass)

- **IoT mode:** a toggle that changes the normal data to smart-device patterns (sensor readings, camera streams).
- **Clonal selection:** when a detector fires, create extra detectors around the attack to improve future detection, like the body making more antibodies.
- **Real dataset:** a loader for the NSL-KDD dataset as future work.

## 15. Risks and Notes

| Risk | Handling |
|---|---|
| Too many false alarms | Increase `self_threshold` or add more normal training samples |
| Attacks missed | Increase detector count |
| Random results differ every run | Use the fixed seed option |
| Scope creep | Do not start stretch goals until all acceptance criteria are checked |

## 16. Instructions to the Coding Agent

- Use **Python only**. Do not introduce other languages or frameworks.
- Follow the build order in section 11 and run tests after each module.
- Keep the code simple and well commented. This is a student project that must be explainable.
- Do not add features beyond this document without asking.
- When finished, update the README with setup steps and a short description of how the immune system analogy works in the code.
