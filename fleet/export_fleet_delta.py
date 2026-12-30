#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""export_fleet_delta — полная матрица δ Автомата Флота.

v0.4: +DM_PODMENA в наблюдениях (сопряжение с ДМ-автоматом).
120 клеток = 8 states × (6 ops + 9 obs). Дыр 0.
Критерий решает. Владелец вне.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "fleet_automaton_delta.json"

Q = ["GHOST", "WIRE", "LIVE", "READY", "DEGRADED", "SEALED", "RECONCILE", "PODMENA"]
OPS = ["MEASURE", "RECONCILE", "PROMOTE", "DEGRADE", "SEAL", "RECORD_PODMENA"]
OBS = [
    "BADGE_MEASURED",
    "CI_RESULT",
    "DRIFT_DETECTED",
    "WITNESS_APPENDED",
    "MANIFEST_HASH",
    "KEY_STATE",
    "PLOMBA_STATE",
    "DEPENDABOT_STATE",
    "DM_PODMENA",
]
ALLOWED = {
    "GHOST": ["MEASURE", "RECONCILE"],
    "WIRE": ["MEASURE", "RECONCILE", "PROMOTE", "DEGRADE"],
    "LIVE": ["MEASURE", "RECONCILE", "PROMOTE", "DEGRADE", "SEAL"],
    "READY": ["MEASURE", "RECONCILE", "DEGRADE", "SEAL"],
    "DEGRADED": ["MEASURE", "RECONCILE", "PROMOTE", "SEAL"],
    "SEALED": ["MEASURE", "RECORD_PODMENA"],
    "RECONCILE": ["MEASURE", "RECONCILE", "PROMOTE", "DEGRADE", "SEAL"],
    "PODMENA": ["RECORD_PODMENA"],
}


def promote_next(q: str) -> str:
    return {
        "GHOST": "WIRE",
        "WIRE": "LIVE",
        "LIVE": "READY",
        "DEGRADED": "RECONCILE",
        "RECONCILE": "LIVE",
    }.get(q, q)


def op_cell(q: str, op: str) -> dict:
    if op not in ALLOWED.get(q, []):
        if q == "PODMENA":
            return {"next": q, "verdict": "ЗАПРЕТ_ХОД_В_PODMENA"}
        if op == "PROMOTE" and q == "GHOST":
            return {"next": q, "verdict": "ЗАПРЕТ_ПРОМОУТ_ИЗ_GHOST"}
        if op == "PROMOTE" and q == "DEGRADED":
            return {"next": q, "verdict": "ЗАПРЕТ_FIX_ВНЕ_RECONCILE"}
        if op == "PROMOTE":
            return {"next": q, "verdict": "ЗАПРЕТ_ПРОМОУТ_БЕЗ_ИЗМЕРЕНИЯ"}
        if op == "SEAL" and q in ("GHOST", "WIRE"):
            return {"next": q, "verdict": "ЗАПРЕТ_SEAL_БЕЗ_ВЕРДИКТА"}
        return {"next": q, "verdict": f"ЗАПРЕТ_{op}_В_{q}"}
    if op == "MEASURE":
        return {"next": q, "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}
    if op == "RECONCILE":
        return {"next": "RECONCILE", "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}
    if op == "PROMOTE":
        return {"next": promote_next(q), "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}
    if op == "DEGRADE":
        return {"next": "DEGRADED", "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}
    if op == "SEAL":
        return {"next": "SEALED", "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}
    if op == "RECORD_PODMENA":
        return {"next": "PODMENA", "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}
    return {"next": q, "verdict": "ПРОПУСТИТЬ_К_УСТРОЙСТВУ"}


def obs_cell(q: str, o: str) -> dict:
    if o == "DM_PODMENA":
        return {"next": "PODMENA", "verdict": "НАБЛЮДЕНИЕ_DM_PODMENA"}
    if o == "DRIFT_DETECTED" and q not in ("RECONCILE", "PODMENA", "SEALED"):
        return {"next": "RECONCILE", "verdict": "НАБЛЮДЕНИЕ_ОБЯЗАТЕЛЬНЫЙ_RECONCILE"}
    if o == "PLOMBA_STATE" and q not in ("DEGRADED", "RECONCILE", "PODMENA", "SEALED"):
        return {"next": "DEGRADED", "verdict": "НАБЛЮДЕНИЕ_PLOMBA_FAIL"}
    if o == "KEY_STATE" and q not in ("DEGRADED", "RECONCILE", "PODMENA", "SEALED"):
        return {"next": "DEGRADED", "verdict": "НАБЛЮДЕНИЕ_KEY_DEAD"}
    if o == "CI_RESULT" and q == "READY":
        return {"next": "DEGRADED", "verdict": "НАБЛЮДЕНИЕ_CI_FAIL"}
    if q == "PODMENA":
        return {"next": "PODMENA", "verdict": "НАБЛЮДЕНИЕ_ЗАПИСАНО"}
    return {"next": q, "verdict": "НАБЛЮДЕНИЕ_ЗАПИСАНО"}


def build() -> dict:
    delta = {}
    for q in Q:
        for op in OPS:
            delta[f"{q}|{op}"] = op_cell(q, op)
        for o in OBS:
            delta[f"{q}|{o}"] = obs_cell(q, o)
    expected = len(Q) * (len(OPS) + len(OBS))
    assert len(delta) == expected, (len(delta), expected)
    return {
        "version": "0.4.0",
        "name": "Fleet Automaton F",
        "principle": "table_is_law",
        "holes": 0,
        "fail_closed": True,
        "owner_outside": True,
        "q0": "GHOST",
        "Q": Q,
        "alphabet": {"ops": OPS, "observations": OBS},
        "allowed_ops": ALLOWED,
        "named_prohibitions": {
            "ЗАПРЕТ_ПРОМОУТ_БЕЗ_ИЗМЕРЕНИЯ": "PROMOTE without fresh MEASURE / green guards",
            "ЗАПРЕТ_FIX_ВНЕ_RECONCILE": "attempt repair/promote from DEGRADED outside RECONCILE",
            "ЗАПРЕТ_SEAL_БЕЗ_ВЕРДИКТА": "SEAL live without reconcile verdict",
            "ЗАПРЕТ_ХОД_В_PODMENA": "any op except RECORD_PODMENA while PODMENA",
            "ЗАПРЕТ_ПРОМОУТ_ИЗ_GHOST": "cannot skip stages from GHOST",
            "ЗАПРЕТ_ИГНОР_DRIFT": "DRIFT_DETECTED without entering RECONCILE",
            "ЗАПРЕТ_ИГНОР_PLOMBA": "PLOMBA_STATE=FAIL without DEGRADE or RECONCILE",
            "ЗАПРЕТ_ИГНОР_KEY": "KEY_STATE=DEAD without DEGRADE or RECONCILE",
            "ЗАПРЕТ_ИГНОР_DM_PODMENA": "DM verdict ПОДМЕНА without PODMENA freeze",
        },
        "coupling": {
            "dm_automaton": "dm/automaton_delta.json + dm/state.json",
            "dm_podmena": "DM state ПОДМЕНА → observation DM_PODMENA → F.PODMENA",
            "noosetka": "world state = projection of F head; house = worst live stage",
            "witness": "append-only ledger; head = fold(events)",
            "key_state": "fail-closed probe; no secret material in ledger",
        },
        "delta_summary": {
            "cells_total": expected,
            "ops_per_state": len(OPS),
            "obs_per_state": len(OBS),
            "note": "Full matrix; unknown symbol => PODMENA",
        },
        "invariants": [
            "totality_zero_holes",
            "every_prohibition_named",
            "determinism",
            "head_reproducible_from_ledger",
            "owner_cannot_bypass_delta",
            "dm_coupling_named",
        ],
        "delta": delta,
    }


def main() -> None:
    law = build()
    OUT.write_text(json.dumps(law, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT} cells={len(law['delta'])} holes=0 version={law['version']}")


if __name__ == "__main__":
    main()
