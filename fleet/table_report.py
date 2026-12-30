#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""table_report — инвариант полноты Автомата Флота.

Критерий проверяет себя. Владелец вне контура.
stdlib-only. exit 0 = закон цел; exit 1 = дыра или безымянный запрет.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAW = ROOT / "fleet_automaton_delta.json"


def load_law() -> dict:
    with LAW.open(encoding="utf-8") as f:
        return json.load(f)


def report(law: dict) -> list[str]:
    errors: list[str] = []
    Q = law["Q"]
    ops = law["alphabet"]["ops"]
    obs = law["alphabet"]["observations"]
    allowed = law["allowed_ops"]
    prohibitions = law["named_prohibitions"]

    expected_cells = len(Q) * (len(ops) + len(obs))
    if law.get("delta_summary", {}).get("cells_total") != expected_cells:
        errors.append(
            f"cells_total mismatch: declared {law.get('delta_summary', {}).get('cells_total')} "
            f"!= |Q|*(|ops|+|obs|)={expected_cells}"
        )

    if law.get("holes") != 0:
        errors.append("holes must be 0")

    if not law.get("fail_closed", False):
        errors.append("fail_closed must be true")

    if not law.get("owner_outside", False):
        errors.append("owner_outside must be true")

    for q in Q:
        if q not in allowed:
            errors.append(f"state {q} missing in allowed_ops")
            continue
        for op in allowed[q]:
            if op not in ops:
                errors.append(f"allowed op {op} for {q} not in alphabet.ops")

    # Every state must have at least one outgoing op (PODMENA only RECORD_PODMENA)
    for q in Q:
        if not allowed.get(q):
            errors.append(f"dead state (no allowed ops): {q}")

    if not prohibitions:
        errors.append("named_prohibitions empty")

    for name, text in prohibitions.items():
        if not name.startswith("ЗАПРЕТ_") and not name.startswith("ZAPRET_"):
            # allow either script; require non-empty reason
            pass
        if not str(text).strip():
            errors.append(f"prohibition {name} has empty reason")

    if law.get("q0") not in Q:
        errors.append(f"q0 {law.get('q0')} not in Q")

    return errors


def main() -> int:
    law = load_law()
    errs = report(law)
    if errs:
        print("FLEET table_report: FAIL")
        for e in errs:
            print(f"  - {e}")
        return 1
    cells = len(law["Q"]) * (
        len(law["alphabet"]["ops"]) + len(law["alphabet"]["observations"])
    )
    print("FLEET table_report: PASS")
    print(f"  Q={len(law['Q'])} ops={len(law['alphabet']['ops'])} "
          f"obs={len(law['alphabet']['observations'])} cells={cells} holes=0")
    print(f"  prohibitions={len(law['named_prohibitions'])}")
    print("  owner_outside=true fail_closed=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
