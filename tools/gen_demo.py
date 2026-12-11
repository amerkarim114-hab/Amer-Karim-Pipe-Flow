#!/usr/bin/env python3
"""Builds demo_data.json for the live page from the real solver."""
import json
import pathlib
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeflow import WATER_20C, pump_power, solve_pipe  # noqa: E402

CASES = [
    ("House supply line", "خط تغذية منزلي", 0.025, 18.0, 0.00025, 0.0000015,
     [("elbow x4", 3.6), ("tee", 1.8), ("valve", 4.0)], 12.0),
    ("Garden hose", "خرطوم حديقة", 0.012, 15.0, 0.00015, 0.000007,
     [("nozzle", 2.0)], 5.0),
    ("Main riser", "عمود رئيسي", 0.08, 30.0, 0.006, 0.000045,
     [("elbow x2", 1.8), ("gate valve", 0.2)], 20.0),
    ("Laboratory tube", "أنبوب معمل", 0.008, 1.2, 0.00002, 0.0,
     [], None),
    ("Irrigation line", "خط ري", 0.05, 120.0, 0.0015, 0.00006,
     [("strainer", 5.0), ("elbow x6", 5.4)], 15.0),
    ("Fire main", "خط حريق", 0.1, 60.0, 0.015, 0.00015,
     [("butterfly valve", 0.6), ("elbow x3", 2.7)], 45.0),
]


def main():
    trusses = []
    for name, arabic, d, length, q, rough, losses, pump_head in CASES:
        r = solve_pipe(WATER_20C, d, length, q, roughness=rough, losses=losses)
        row = {
            "name": name,
            "arabic": arabic,
            "diameter": d,
            "length": length,
            "flow_rate": q,
            "roughness": rough,
            "pump_head": pump_head,
            "result": r.as_dict(),
        }
        if pump_head is not None:
            row["pump_power"] = pump_power(WATER_20C, q, pump_head, 0.7)
        trusses.append(row)
    payload = {
        "project": "Amer Karim Pipe Flow",
        "generated_by": "tools/gen_demo.py",
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "source": "pipeflow.core.solve_pipe (Python)",
        "fluid": WATER_20C.name,
        "cases": trusses,
    }
    out = ROOT / "demo_data.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.name}: {len(trusses)} cases")


if __name__ == "__main__":
    main()
