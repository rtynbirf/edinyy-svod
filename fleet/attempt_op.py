#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""attempt_op — суд команды Автомата Флота.

Воля подаёт ход. δ судит. Запрет именован и может быть записан в ledger.
Критерий решает. Владелец вне.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LAW_PATH = ROOT / "fleet_automaton_delta.json"
LEDGER = ROOT / "ledger.jsonl"
STATE = ROOT / "state.json"


def load_law() -> dict:
    with LAW_PATH.open(encoding="utf-8") as f:
        return json.load(f)


def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    law = load_law()
    return {"state": law["q0"], "version": law["version"]}


def save_state(st: dict) -> None:
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_ledger(obj: dict) -> None:
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def attempt(op: str, record: bool = True) -> dict:
    law = load_law()
    st = load_state()
    q = st["state"]
    key = f"{q}|{op}"
    cell = law.get("delta", {}).get(key)
    if cell is None:
        result = {
            "allowed": False,
            "from": q,
            "op": op,
            "next": "PODMENA",
            "verdict": "FAIL_CLOSED_UNKNOWN_SYMBOL",
        }
        st["state"] = "PODMENA"
    else:
        allowed = not str(cell["verdict"]).startswith("ЗАПРЕТ") and cell["verdict"] != "FAIL_CLOSED_UNKNOWN_SYMBOL"
        result = {
            "allowed": allowed,
            "from": q,
            "op": op,
            "next": cell["next"],
            "verdict": cell["verdict"],
        }
        if allowed:
            st["state"] = cell["next"]
        elif cell["next"] == "PODMENA":
            st["state"] = "PODMENA"
    if record:
        append_ledger({
            "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "event": "ATTEMPT_OP",
            "symbol": op,
            "from": result["from"],
            "next": result["next"],
            "verdict": result["verdict"],
            "allowed": result["allowed"],
            "actor": "criterion",
        })
        save_state(st)
    result["state_after"] = st["state"]
    return result


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("usage: attempt_op.py <OP> [--dry]")
        print("ops:", ", ".join(load_law()["alphabet"]["ops"]))
        return 2
    op = argv[1]
    dry = "--dry" in argv
    r = attempt(op, record=not dry)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["allowed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
