#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""observe — живые наблюдения флота → символы Σ Автомата Флота.

Читает публичные факты (API / raw), мапит в Σ_obs, применяет δ, пишет ledger.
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
LAW_PATH = ROOT / "fleet_automaton_delta.json"
LEDGER = ROOT / "ledger.jsonl"
STATE = ROOT / "state.json"
EXPORT = ROOT / "export_fleet_delta.py"

USER = "rtynbirf"
SWARM_HEALTH = (
    f"https://raw.githubusercontent.com/{USER}/{USER}/main/swarm_health.json"
)
META_MAP = f"https://raw.githubusercontent.com/{USER}/meta/main/map.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_json(url: str, timeout: float = 20.0) -> dict | list | None:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "fleet-criterion-observe/0.3", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
        return None


def load_law() -> dict:
    if not LAW_PATH.exists() or not (json.loads(LAW_PATH.read_text(encoding="utf-8")).get("delta")):
        if EXPORT.exists():
            import subprocess

            subprocess.check_call([sys.executable, str(EXPORT)], cwd=str(ROOT))
    return json.loads(LAW_PATH.read_text(encoding="utf-8"))


def load_state(law: dict) -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"state": law["q0"], "version": law.get("version", "0.3.0")}


def save_state(st: dict) -> None:
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_ledger(obj: dict) -> None:
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def apply_obs(law: dict, state: str, symbol: str) -> tuple[str, str]:
    key = f"{state}|{symbol}"
    cell = law.get("delta", {}).get(key)
    if cell is None:
        return "PODMENA", "FAIL_CLOSED_UNKNOWN_SYMBOL"
    return cell["next"], cell["verdict"]


def collect_observations() -> list[dict]:
    """Факты → список {symbol, detail, source}."""
    out: list[dict] = []

    health = http_json(SWARM_HEALTH)
    if health is None:
        out.append(
            {
                "symbol": "DRIFT_DETECTED",
                "detail": {"reason": "swarm_health_unreachable"},
                "source": SWARM_HEALTH,
            }
        )
    else:
        wounds = (health.get("wounds") or {}).get("count", 0)
        if wounds and int(wounds) > 0:
            out.append(
                {
                    "symbol": "CI_RESULT",
                    "detail": {
                        "wounds": wounds,
                        "repos": (health.get("wounds") or {}).get("repos"),
                    },
                    "source": SWARM_HEALTH,
                }
            )
        out.append(
            {
                "symbol": "BADGE_MEASURED",
                "detail": {
                    "generated_at": health.get("generated_at"),
                    "wounds": wounds,
                    "open_prs": (health.get("open_prs") or {}).get("count"),
                },
                "source": SWARM_HEALTH,
            }
        )

    meta = http_json(META_MAP)
    if meta is None:
        out.append(
            {
                "symbol": "DRIFT_DETECTED",
                "detail": {"reason": "meta_map_unreachable"},
                "source": META_MAP,
            }
        )
    else:
        out.append(
            {
                "symbol": "MANIFEST_HASH",
                "detail": {
                    "repos": meta.get("repos"),
                    "repos_hash": meta.get("repos_hash"),
                    "generated_at": meta.get("generated_at"),
                },
                "source": META_MAP,
            }
        )

    # Public Actions sample: disciplina-myshleniya (plomba historically red)
    runs_url = (
        f"https://api.github.com/repos/{USER}/disciplina-myshleniya/actions/runs"
        f"?per_page=1&status=completed"
    )
    runs = http_json(runs_url)
    if isinstance(runs, dict) and runs.get("workflow_runs"):
        last = runs["workflow_runs"][0]
        conclusion = last.get("conclusion")
        if conclusion and conclusion != "success":
            out.append(
                {
                    "symbol": "PLOMBA_STATE",
                    "detail": {
                        "repo": "disciplina-myshleniya",
                        "conclusion": conclusion,
                        "html_url": last.get("html_url"),
                        "name": last.get("name"),
                    },
                    "source": runs_url,
                }
            )
        else:
            out.append(
                {
                    "symbol": "CI_RESULT",
                    "detail": {
                        "repo": "disciplina-myshleniya",
                        "conclusion": conclusion or "unknown",
                    },
                    "source": runs_url,
                }
            )

    return out


def run_observe(dry: bool = False) -> dict:
    law = load_law()
    st = load_state(law)
    q = st["state"]
    observations = collect_observations()
    applied = []

    for obs in observations:
        symbol = obs["symbol"]
        nxt, verdict = apply_obs(law, q, symbol)
        entry = {
            "ts": utc_now(),
            "event": "OBSERVE",
            "symbol": symbol,
            "from": q,
            "next": nxt,
            "verdict": verdict,
            "detail": obs.get("detail"),
            "source": obs.get("source"),
            "actor": "criterion",
        }
        applied.append(entry)
        # observation may move head per delta
        q = nxt
        if not dry:
            append_ledger(entry)

    st["state"] = q
    st["version"] = law.get("version", st.get("version"))
    st["last_observe"] = utc_now()
    if not dry:
        save_state(st)
        append_ledger(
            {
                "ts": utc_now(),
                "event": "OBSERVE_CYCLE",
                "symbol": "BADGE_MEASURED",
                "count": len(applied),
                "state": q,
                "actor": "criterion",
            }
        )

    return {"state": q, "observations": applied, "dry": dry}


def main(argv: list[str]) -> int:
    dry = "--dry" in argv
    result = run_observe(dry=dry)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
