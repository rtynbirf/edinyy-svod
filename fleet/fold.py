#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fold — голова Автомата Флота из журнала.

head = fold(events). Детерминизм. stdlib-only.
Критерий решает. Владелец вне.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAW_PATH = ROOT / "fleet_automaton_delta.json"
LEDGER = ROOT / "ledger.jsonl"


def load_law() -> dict:
    with LAW_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def load_events(path: Path) -> list[dict]:
    if not path.exists():
        return []
    ev = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        ev.append(json.loads(line))
    return ev


def apply_symbol(law: dict, state: str, symbol: str) -> tuple[str, str]:
    key = f"{state}|{symbol}"
    cell = law.get("delta", {}).get(key)
    if cell is None:
        return "PODMENA", "FAIL_CLOSED_UNKNOWN_SYMBOL"
    return cell["next"], cell["verdict"]


def fold(law: dict, events: list[dict]) -> dict:
    state = law["q0"]
    prev = "0" * 64
    meta_events = {
        "FLEET_LAW_INTRODUCED",
        "FLEET_TABLE_REPORT_SKELETON",
        "FLEET_DELTA_FULL",
        "FLEET_FOLD_ATTEMPT",
        "ATTEMPT_OP",
    }
    for i, e in enumerate(events):
        symbol = e.get("symbol") or e.get("event") or e.get("op")
        verdict = "НАБЛЮДЕНИЕ_ЗАПИСАНО"
        if not symbol:
            state, verdict = "PODMENA", "FAIL_CLOSED_MISSING_SYMBOL"
        else:
            sym = str(symbol)
            if sym in meta_events or (
                sym not in law["alphabet"]["ops"]
                and sym not in law["alphabet"]["observations"]
            ):
                verdict = "НАБЛЮДЕНИЕ_ЗАПИСАНО"
            else:
                state, verdict = apply_symbol(law, state, sym)
        payload = json.dumps({"i": i, "e": e, "state": state}, sort_keys=True, ensure_ascii=False)
        prev = hashlib.sha256((prev + payload).encode("utf-8")).hexdigest()
    return {
        "state": state,
        "chain_len": len(events),
        "head_sha256": prev if events else hashlib.sha256(b"GENESIS").hexdigest(),
        "q0": law["q0"],
    }


def main() -> int:
    law = load_law()
    events = load_events(LEDGER)
    head = fold(law, events)
    print(json.dumps(head, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
