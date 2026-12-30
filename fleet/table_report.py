#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""table_report — инвариант полноты Автомата Флота v0.2.

112 клеток. Дыр 0. Fail-closed. owner_outside.
Если delta неполная — вызывает export_fleet_delta и перепроверяет.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAW = ROOT / "fleet_automaton_delta.json"
EXPORT = ROOT / "export_fleet_delta.py"


def load_law() -> dict:
    return json.loads(LAW.read_text(encoding="utf-8"))


def ensure_full_delta(law: dict) -> dict:
    Q = law["Q"]
    ops = law["alphabet"]["ops"]
    obs = law["alphabet"]["observations"]
    expected = len(Q) * (len(ops) + len(obs))
    delta = law.get("delta") or {}
    if len(delta) == expected:
        return law
    if not EXPORT.exists():
        raise SystemExit("delta incomplete and export_fleet_delta.py missing")
    subprocess.check_call([sys.executable, str(EXPORT)], cwd=str(ROOT))
    return load_law()


def report(law: dict) -> list[str]:
    errors: list[str] = []
    Q = law["Q"]
    ops = law["alphabet"]["ops"]
    obs = law["alphabet"]["observations"]
    expected = len(Q) * (len(ops) + len(obs))
    delta = law.get("delta") or {}
    if len(delta) != expected:
        errors.append(f"delta cells {len(delta)} != expected {expected}")
    if law.get("holes") != 0:
        errors.append("holes must be 0")
    if not law.get("fail_closed", False):
        errors.append("fail_closed must be true")
    if not law.get("owner_outside", False):
        errors.append("owner_outside must be true")
    for q in Q:
        for sym in ops + obs:
            key = f"{q}|{sym}"
            if key not in delta:
                errors.append(f"missing cell {key}")
            elif "next" not in delta[key] or "verdict" not in delta[key]:
                errors.append(f"malformed cell {key}")
    if law.get("q0") not in Q:
        errors.append("q0 not in Q")
    if not law.get("named_prohibitions"):
        errors.append("named_prohibitions empty")
    return errors


def main() -> int:
    law = load_law()
    law = ensure_full_delta(law)
    errs = report(law)
    if errs:
        print("FLEET table_report: FAIL")
        for e in errs:
            print(f"  - {e}")
        return 1
    print("FLEET table_report: PASS")
    print(
        f"  version={law.get('version')} Q={len(law['Q'])} "
        f"cells={len(law.get('delta') or {})} holes=0"
    )
    print("  owner_outside=true fail_closed=true")
    return 0


if __name__ == "__main__":
    sys.exit(main())
