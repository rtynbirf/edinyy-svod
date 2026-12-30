#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cycle — полный такт критерия флота.

observe → vf → (если drift и δ разрешает) attempt_op RECONCILE → vf
+ VF_WORLDS: выборка миров из meta/map (наличие noo-manifest).
Критерий решает. Владелец вне. stdlib-only.
"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# local imports as scripts in same dir
sys.path.insert(0, str(ROOT))

import attempt_op as attempt_mod  # noqa: E402
import observe as observe_mod  # noqa: E402
import vf as vf_mod  # noqa: E402

META_MAP = "https://raw.githubusercontent.com/rtynbirf/meta/main/map.json"
SAMPLE_WORLDS = [
    "edinyy-svod",
    "disciplina-myshleniya",
    "noosetka",
    "meta",
    "inv-automat",
    "nemoy-svidetel",
    "polymath-multiagent",
    "cell-swarm",
]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_ok(url: str, timeout: float = 12.0) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": "fleet-criterion-cycle/0.6"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= getattr(resp, "status", 200) < 300
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
        return False


def vf_worlds(sample: list[str] | None = None) -> dict:
    """VF_WORLDS: declared presence of noo-manifest on sample worlds."""
    names = sample or SAMPLE_WORLDS
    results = []
    for name in names:
        url = f"https://raw.githubusercontent.com/rtynbirf/{name}/main/noo-manifest.json"
        ok = http_ok(url)
        results.append({"world": name, "noo_manifest": ok, "url": url})
    present = sum(1 for r in results if r["noo_manifest"])
    # soft VF: report ratio; ok if majority of sample has manifest OR sample empty
    ratio = present / len(results) if results else 1.0
    return {
        "id": "VF_WORLDS",
        "ok": ratio >= 0.5,
        "reason": f"noo_manifest {present}/{len(results)} sample",
        "ratio": ratio,
        "sample": results,
    }


def maybe_reconcile(dry: bool) -> dict | None:
    """Подать RECONCILE только если δ разрешает из текущего state."""
    law = attempt_mod.load_law()
    st = attempt_mod.load_state()
    q = st["state"]
    # если уже RECONCILE — не дублируем без нужды
    if q == "RECONCILE":
        return {"skipped": True, "reason": "already_RECONCILE", "state": q}
    cell = law.get("delta", {}).get(f"{q}|RECONCILE")
    if cell is None:
        return {"skipped": True, "reason": "no_cell", "state": q}
    allowed = not str(cell["verdict"]).startswith("ЗАПРЕТ")
    if not allowed:
        return {
            "skipped": True,
            "reason": "delta_forbid",
            "state": q,
            "verdict": cell["verdict"],
        }
    return attempt_mod.attempt("RECONCILE", record=not dry)


def run_cycle(dry: bool = False) -> dict:
    out: dict = {"ts": utc_now(), "dry": dry, "actor": "criterion"}

    # 1) observe
    obs = observe_mod.run_observe(dry=dry)
    out["observe"] = {"state": obs.get("state"), "n": len(obs.get("observations") or [])}

    # 2) vf (+ worlds)
    proj = vf_mod.run_vf(write=not dry)
    worlds = vf_worlds()
    # merge VF_WORLDS into projection report
    vfs = list(proj.get("verification_functions") or [])
    vfs.append(worlds)
    proj["verification_functions"] = vfs
    proj["vf_all_green"] = all(v.get("ok") for v in vfs)
    if not dry:
        vf_mod.PROJECTION.write_text(
            json.dumps(proj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    out["vf"] = {
        "vf_all_green": proj.get("vf_all_green"),
        "house": proj.get("house"),
        "accept_world": (proj.get("noosetka") or {}).get("accept_world"),
        "checks": [{k: v.get(k) for k in ("id", "ok", "reason")} for v in vfs],
    }

    # 3) auto RECONCILE if drift / not green and delta allows
    need = (not proj.get("vf_all_green")) or any(
        (v.get("id") == "VF_NOO" and v.get("drift")) for v in vfs
    )
    out["reconcile_needed"] = need
    if need:
        out["reconcile"] = maybe_reconcile(dry=dry)
        # re-vf after move
        proj2 = vf_mod.run_vf(write=not dry)
        out["vf_after"] = {
            "house": proj2.get("house"),
            "vf_all_green": proj2.get("vf_all_green"),
        }
    else:
        out["reconcile"] = {"skipped": True, "reason": "vf_green"}

    return out


def main(argv: list[str]) -> int:
    dry = "--dry" in argv
    result = run_cycle(dry=dry)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    # exit 0 always for cycle runner — criterion records; CI not red on DEGRADED
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
