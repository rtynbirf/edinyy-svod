#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vf — Verification Functions Автомата Флота.

Планка VeriMAP-стиля: субтаск/мир не «принят», пока VF не зелёный.
Проекция головы F → declared state для Ноосетки (дом = худшая ступень).
Критерий решает. Владелец вне. stdlib-only.
"""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
LAW = ROOT / "fleet_automaton_delta.json"
STATE = ROOT / "state.json"
LEDGER = ROOT / "ledger.jsonl"
EXPORT = ROOT / "export_fleet_delta.py"
TABLE = ROOT / "table_report.py"
PROJECTION = ROOT / "projection.json"
NOO_MANIFEST = REPO / "noo-manifest.json"

STAGE_ORDER = ["GHOST", "WIRE", "LIVE", "READY", "DEGRADED", "RECONCILE", "SEALED", "PODMENA"]

# худшая «живая» ступень для дома (меньше индекс у ранних — но DEGRADED хуже READY)
WORST_RANK = {
    "PODMENA": 0,
    "DEGRADED": 1,
    "RECONCILE": 2,
    "GHOST": 3,
    "WIRE": 4,
    "LIVE": 5,
    "READY": 6,
    "SEALED": 7,
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def ensure_law() -> dict:
    raw = load_json(LAW) or {}
    if not raw.get("delta") and EXPORT.exists():
        subprocess.check_call([sys.executable, str(EXPORT)], cwd=str(ROOT))
        raw = load_json(LAW) or {}
    return raw


def vf_table_report() -> dict:
    if not TABLE.exists():
        return {"id": "VF_TABLE", "ok": False, "reason": "table_report.py missing"}
    p = subprocess.run([sys.executable, str(TABLE)], cwd=str(ROOT), capture_output=True, text=True)
    return {
        "id": "VF_TABLE",
        "ok": p.returncode == 0,
        "reason": "PASS" if p.returncode == 0 else (p.stdout or p.stderr)[:500],
    }


def vf_head_consistency(law: dict, st: dict) -> dict:
    q = (st or {}).get("state")
    if q not in law.get("Q", []):
        return {"id": "VF_HEAD", "ok": False, "reason": f"state {q} not in Q"}
    if not law.get("owner_outside"):
        return {"id": "VF_HEAD", "ok": False, "reason": "owner_outside false"}
    if law.get("holes") != 0:
        return {"id": "VF_HEAD", "ok": False, "reason": "holes != 0"}
    return {"id": "VF_HEAD", "ok": True, "reason": f"state={q}"}


def vf_delta_totality(law: dict) -> dict:
    Q = law.get("Q") or []
    ops = (law.get("alphabet") or {}).get("ops") or []
    obs = (law.get("alphabet") or {}).get("observations") or []
    expected = len(Q) * (len(ops) + len(obs))
    delta = law.get("delta") or {}
    ok = len(delta) == expected and expected > 0
    return {
        "id": "VF_DELTA",
        "ok": ok,
        "reason": f"cells={len(delta)} expected={expected}",
    }


def vf_noo_declared(st: dict) -> dict:
    """declared канон в noo-manifest vs голова F."""
    man = load_json(NOO_MANIFEST)
    if not man:
        # try remote
        try:
            with urllib.request.urlopen(
                "https://raw.githubusercontent.com/rtynbirf/edinyy-svod/main/noo-manifest.json",
                timeout=15,
            ) as r:
                man = json.loads(r.read().decode("utf-8"))
        except Exception:
            return {"id": "VF_NOO", "ok": False, "reason": "noo-manifest unreachable"}
    declared = (man.get("канон") or man.get("canon") or "").upper()
    head = (st or {}).get("state", "GHOST")
    # если манифест говорит READY, а голова хуже LIVE — drift
    drift = declared == "READY" and head in ("GHOST", "WIRE", "DEGRADED", "PODMENA", "RECONCILE")
    return {
        "id": "VF_NOO",
        "ok": not drift,
        "reason": f"declared={declared or '—'} head={head}" + (" DRIFT" if drift else ""),
        "declared": declared,
        "head": head,
        "drift": drift,
    }


def project(law: dict, st: dict, vfs: list) -> dict:
    head = (st or {}).get("state", law.get("q0", "GHOST"))
    house = head  # один организм: дом = голова F (worst among live = head itself at fleet level)
    all_ok = all(v.get("ok") for v in vfs)
    return {
        "ts": utc_now(),
        "schema": "fleet-projection/1",
        "principle": "table_is_law",
        "owner_outside": True,
        "fleet_state": head,
        "house": house,
        "house_rank": WORST_RANK.get(head, 99),
        "vf_all_green": all_ok,
        "verification_functions": vfs,
        "noosetka": {
            "projection": "fleet head is declared organism stage",
            "house_rule": "house = F.head (worst live at account level)",
            "accept_world": all_ok and head in ("LIVE", "READY"),
        },
        "coupling": {
            "dm": "dm/state.json → observe",
            "witness": "ledger.jsonl → fold",
            "meta": "map.json → MANIFEST_HASH",
        },
    }


def run_vf(write: bool = True) -> dict:
    law = ensure_law()
    st = load_json(STATE) or {"state": law.get("q0", "GHOST")}
    vfs = [
        vf_table_report(),
        vf_delta_totality(law),
        vf_head_consistency(law, st),
        vf_noo_declared(st),
    ]
    proj = project(law, st, vfs)
    if write:
        PROJECTION.write_text(json.dumps(proj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return proj


def main(argv: list[str]) -> int:
    dry = "--dry" in argv
    proj = run_vf(write=not dry)
    print(json.dumps(proj, ensure_ascii=False, indent=2))
    return 0 if proj.get("vf_all_green") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
