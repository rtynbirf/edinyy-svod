#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""observe — живые наблюдения флота → символы Σ Автомата Флота.

v0.4: ДМ-state → DM_PODMENA / DRIFT; KEY_STATE fail-closed (без раскрытия секрета).
Критерий решает. Владелец вне. stdlib-only.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
LAW_PATH = ROOT / "fleet_automaton_delta.json"
LEDGER = ROOT / "ledger.jsonl"
STATE = ROOT / "state.json"
EXPORT = ROOT / "export_fleet_delta.py"
DM_STATE_LOCAL = REPO / "dm" / "state.json"

USER = "rtynbirf"
SWARM_HEALTH = f"https://raw.githubusercontent.com/{USER}/{USER}/main/swarm_health.json"
META_MAP = f"https://raw.githubusercontent.com/{USER}/meta/main/map.json"
DM_STATE_URL = f"https://raw.githubusercontent.com/{USER}/edinyy-svod/main/dm/state.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def http_json(url: str, timeout: float = 20.0, token: str | None = None):
    headers = {"User-Agent": "fleet-criterion-observe/0.4", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8")), getattr(resp, "status", 200)
    except urllib.error.HTTPError as e:
        return None, e.code
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None, 0


def load_law() -> dict:
    if LAW_PATH.exists():
        raw = json.loads(LAW_PATH.read_text(encoding="utf-8"))
    else:
        raw = {}
    if not raw.get("delta") and EXPORT.exists():
        subprocess.check_call([sys.executable, str(EXPORT)], cwd=str(ROOT))
        raw = json.loads(LAW_PATH.read_text(encoding="utf-8"))
    return raw


def load_state(law: dict) -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"state": law["q0"], "version": law.get("version", "0.4.0")}


def save_state(st: dict) -> None:
    STATE.write_text(json.dumps(st, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_ledger(obj: dict) -> None:
    with LEDGER.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def apply_obs(law: dict, state: str, symbol: str):
    cell = law.get("delta", {}).get(f"{state}|{symbol}")
    if cell is None:
        return "PODMENA", "FAIL_CLOSED_UNKNOWN_SYMBOL"
    return cell["next"], cell["verdict"]


def read_dm_state() -> dict | None:
    if DM_STATE_LOCAL.exists():
        try:
            return json.loads(DM_STATE_LOCAL.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    data, code = http_json(DM_STATE_URL)
    if code == 200 and isinstance(data, dict):
        return data
    return None


def probe_key_state() -> dict | None:
    """Fail-closed: факт живости auth-пробы. Секретный материал не читается и не пишется."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        # нет токена в среде → не утверждаем DEAD (локальный прогон без секрета)
        return {
            "symbol": "WITNESS_APPENDED",
            "detail": {"key_probe": "skipped_no_token_in_env", "policy": "fail_closed_no_disclosure"},
            "source": "env",
        }
    data, code = http_json("https://api.github.com/user", token=token)
    if code == 200 and isinstance(data, dict):
        # только факт: login присутствует, без токена
        return {
            "symbol": "BADGE_MEASURED",
            "detail": {"key_probe": "alive", "login_present": bool(data.get("login"))},
            "source": "api.github.com/user",
        }
    return {
        "symbol": "KEY_STATE",
        "detail": {"key_probe": "dead_or_denied", "http": code, "policy": "fail_closed_no_disclosure"},
        "source": "api.github.com/user",
    }


def collect_observations() -> list:
    out = []

    health, code = http_json(SWARM_HEALTH)
    if health is None:
        out.append({"symbol": "DRIFT_DETECTED", "detail": {"reason": "swarm_health_unreachable", "http": code}, "source": SWARM_HEALTH})
    else:
        wounds = int((health.get("wounds") or {}).get("count") or 0)
        out.append({
            "symbol": "BADGE_MEASURED",
            "detail": {
                "generated_at": health.get("generated_at"),
                "wounds": wounds,
                "open_prs": (health.get("open_prs") or {}).get("count"),
            },
            "source": SWARM_HEALTH,
        })
        if wounds > 0:
            out.append({
                "symbol": "PLOMBA_STATE",
                "detail": {"wounds": wounds, "repos": (health.get("wounds") or {}).get("repos")},
                "source": SWARM_HEALTH,
            })

    meta, code = http_json(META_MAP)
    if meta is None:
        out.append({"symbol": "DRIFT_DETECTED", "detail": {"reason": "meta_map_unreachable", "http": code}, "source": META_MAP})
    else:
        out.append({
            "symbol": "MANIFEST_HASH",
            "detail": {
                "repos": meta.get("repos"),
                "repos_hash": meta.get("repos_hash"),
                "generated_at": meta.get("generated_at"),
            },
            "source": META_MAP,
        })

    runs_url = f"https://api.github.com/repos/{USER}/disciplina-myshleniya/actions/runs?per_page=1&status=completed"
    runs, _ = http_json(runs_url)
    if isinstance(runs, dict) and runs.get("workflow_runs"):
        last = runs["workflow_runs"][0]
        conclusion = last.get("conclusion")
        if conclusion and conclusion != "success":
            out.append({
                "symbol": "PLOMBA_STATE",
                "detail": {"repo": "disciplina-myshleniya", "conclusion": conclusion, "html_url": last.get("html_url")},
                "source": runs_url,
            })
        else:
            out.append({
                "symbol": "CI_RESULT",
                "detail": {"repo": "disciplina-myshleniya", "conclusion": conclusion or "unknown"},
                "source": runs_url,
            })

    # --- сопряжение с ДМ ---
    dm = read_dm_state()
    if dm is None:
        out.append({"symbol": "DRIFT_DETECTED", "detail": {"reason": "dm_state_unreachable"}, "source": str(DM_STATE_LOCAL)})
    else:
        dm_state = dm.get("state")
        chain_ok = (dm.get("chain") or {}).get("ok", True)
        gaps = dm.get("open_gaps") or []
        out.append({
            "symbol": "WITNESS_APPENDED",
            "detail": {
                "dm_state": dm_state,
                "chain_ok": chain_ok,
                "chain_n": (dm.get("chain") or {}).get("n"),
                "open_gaps": gaps,
            },
            "source": "dm/state.json",
        })
        if dm_state == "ПОДМЕНА":
            out.append({
                "symbol": "DM_PODMENA",
                "detail": {"dm_state": dm_state, "chain_ok": chain_ok},
                "source": "dm/state.json",
            })
        elif not chain_ok or gaps:
            out.append({
                "symbol": "DRIFT_DETECTED",
                "detail": {"dm_state": dm_state, "chain_ok": chain_ok, "open_gaps": gaps},
                "source": "dm/state.json",
            })

    # --- KEY_STATE fail-closed ---
    key_obs = probe_key_state()
    if key_obs:
        out.append(key_obs)

    return out


def run_observe(dry: bool = False) -> dict:
    law = load_law()
    st = load_state(law)
    q = st["state"]
    applied = []
    for obs in collect_observations():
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
        q = nxt
        if not dry:
            append_ledger(entry)
    st["state"] = q
    st["version"] = law.get("version", st.get("version"))
    st["last_observe"] = utc_now()
    if not dry:
        save_state(st)
        append_ledger({"ts": utc_now(), "event": "OBSERVE_CYCLE", "count": len(applied), "state": q, "actor": "criterion"})
    return {"state": q, "observations": applied, "dry": dry}


def main(argv: list[str]) -> int:
    print(json.dumps(run_observe(dry="--dry" in argv), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
