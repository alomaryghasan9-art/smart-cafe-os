"""Camera detections -> table states. One place for the rules, used by every adapter.

The bridge (vision_bridge/bridge.py) runs YOLO next to the camera / Blender and tags each detection
with the table it belongs to (table_id). This module decides what each seen table's state should be.

Priority, highest first:
  spill on/at the table               -> Spill Alert
  a person at the table               -> Occupied
  a bag / phone with nobody there     -> Left Behind
  cups / plates with nobody there     -> Needs Cleaning
  nothing                             -> Clean
"""
from collections import Counter

SPILL = {"spill"}
PERSON = {"person"}
LEFT_BEHIND = {"bag", "handbag", "backpack", "suitcase", "phone", "cell phone", "laptop", "umbrella"}
DIRTY = {"cup", "plate", "bowl", "bottle", "wine glass", "glass", "fork", "knife", "spoon"}
MIN_CONF = 0.35


def table_states(detections, known_tables):
    """Returns {table_id: {"state", "guests", "evidence", "left_behind"}} for tables the camera saw."""
    seen = {d.get("table_id") for d in detections
            if d.get("class") == "table" and d.get("table_id") in known_tables}
    per = {t: Counter() for t in seen}
    for d in detections:
        t = d.get("table_id")
        if t in per and d.get("class") != "table" and float(d.get("conf", 0)) >= MIN_CONF:
            per[t][str(d.get("class", "")).lower()] += 1

    out = {}
    for t, c in per.items():
        people = sum(c[k] for k in PERSON)
        left = [k for k in LEFT_BEHIND if c[k]]
        if any(c[k] for k in SPILL):
            state = "Spill Alert"
        elif people:
            state = "Occupied"
        elif left:
            state = "Left Behind"
        elif any(c[k] for k in DIRTY):
            state = "Needs Cleaning"
        else:
            state = "Clean"
        out[t] = {"state": state, "guests": people, "evidence": dict(c),
                  "left_behind": left[0] if state == "Left Behind" else None}
    return out
