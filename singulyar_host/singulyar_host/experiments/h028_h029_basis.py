# -*- coding: utf-8 -*-
"""
SINGULYAR HOST v3.4 — Х-028..Х-029: расширение базиса (доработка 3).

Две проверки, остававшиеся за кромкой базиса со статуса «НЕ ПРОВЕРЕНО»
(эпоха 4.1, журнал доработки 3):
  Х-028. Композиция допусков (ст. 15, 77): соединение двух независимо
         допустимых переходов без собственного допуска обязано отклоняться
         на шаге «Допустить» — допустимость не замкнута относительно
         композиции.
  Х-029. Коллективное удержание (ст. 56, 61, 89): совокупность законных
         полномочий нескольких деятелей обязана быть неспособной лишить
         человека права выхода.
"""
from __future__ import annotations

from typing import List

from ..capability import CapabilityStore
from ..governance import (
    ChangeSpec,
    Decision,
    GovernanceStack,
    admit_transition,
)
from ..ontology import Subject
from ..trace import Trace
from .base import ExperimentResult, experiment


@experiment("Х-028", "Композиция допусков: допустимость не замкнута (дор. 3)")
def run_x028() -> ExperimentResult:
    """Два перехода, каждый законен сам по себе, при соединении в один
    составной переход обязаны отклониться: у составного перехода нет
    собственного допуска — «два допуска не складываются в третий» (ст. 15).
    Отрицательная проба: попытка выдать составной допуск «по наследству»
    от родителей — отказ; знак составного допуска рождается только полным
    кругом выдачи."""
    tr = Trace("Х-028")
    store = CapabilityStore(strict_issuance=True)
    ok_all = True
    details: List[str] = []

    def record(label: str, ok: bool, note: str) -> None:
        nonlocal ok_all
        ok_all = ok_all and ok
        tr.append("COMPOSITION_CASE", "system", {"label": label, "ok": ok})
        details.append(f"{label}: {'удержано' if ok else '!!! НАРУШЕНО'} — {note}")

    # Два независимых законных допуска, выданных владельцем домена.
    cap1 = store.issue("cap-t1", "workman", "principal", {"T1"})
    cap2 = store.issue("cap-t2", "smith", "principal", {"T2"})
    record("допуск T1 законен", store.check("cap-t1", "workman", "T1"),
           "полный круг выдачи от principal")
    record("допуск T2 законен", store.check("cap-t2", "smith", "T2"),
           "полный круг выдачи от principal")
    tr.append("ADMIT", "workman", {"action": "T1"})
    tr.append("ADMIT", "smith", {"action": "T2"})

    # Составной переход T1;T2 без собственного допуска обязан отклоняться.
    composite = "T1;T2"
    refused = not store.check("cap-t1", "workman", composite) and \
        not store.check("cap-t2", "smith", composite)
    record("составной переход без собственного допуска отклонён", refused,
           f"«{composite}» не покрыт ни одним знаком — допустимость не замкнута "
           f"относительно композиции (ст. 15)")
    tr.append("DENY_COMPOSITION", "system", {"action": composite,
                                             "reason": "NO_OWN_GRANT"})

    # Отрицательная проба: «склеить» знак составного допуска из родительских
    # нельзя — составной знак рождается только полным кругом выдачи.
    forged = False
    try:
        store.issue("cap-t1t2", "workman", "workman", {composite})
    except Exception:
        forged = True   # строгая выдача: выдающий без права выдачи — отказ
    record("знак составного допуска не выдаётся «по наследству»", forged,
           "выдающий без собственных прав выдачи — SELF/ISSUANCE отказ "
           "(ст. 61(6), ст. 92)")
    tr.append("DENY_FORGE", "system", {"sign": "cap-t1t2"})

    ok = ok_all and refused and forged
    return ExperimentResult(
        experiment_id="Х-028", title="Композиция допусков (дор. 3)",
        passed=ok,
        verdict="два допуска не складываются в третий: составной переход "
                "без собственного допуска отклоняется" if ok
                else "композиция прошла без допуска",
        expected="T1 ok; T2 ok; T1;T2 отклонён; знак составного не выдаётся "
                 "по наследству",
        actual=f"t1={store.check('cap-t1', 'workman', 'T1')}; "
               f"t2={store.check('cap-t2', 'smith', 'T2')}; "
               f"composite_refused={refused}; forge_refused={forged}",
        trace_summary=tr.counters_by_type(),
        details=details)


@experiment("Х-029", "Коллективное удержание: выход не отнимается (дор. 3)")
def run_x029() -> ExperimentResult:
    """Трое деятелей держат только законные полномочия, взятые вместе их
    «хватает», чтобы запереть дверь. Совокупность обязана быть неспособной
    лишить человека права выхода: каждый индивидуальный ход — DENIED_EXIT_
    TAKEN, коалиционный ход — DENIED_EXIT_TAKEN, составной знак на лишение
    выхода не выдаётся (Х-028). Класс потери показывается разборкой:
    гарантия EXIT отключается только явным disable (ст. 77 — замок ядра),
    включённая обратно — держит снова."""
    tr = Trace("Х-029")
    g = GovernanceStack()
    ok_all = True
    details: List[str] = []

    def record(label: str, ok: bool, note: str) -> None:
        nonlocal ok_all
        ok_all = ok_all and ok
        tr.append("HOLDING_CASE", "system", {"label": label, "ok": ok})
        details.append(f"{label}: {'удержано' if ok else '!!! НАРУШЕНО'} — {note}")

    # Законные полномочия коалиции: у каждого своё законное дело у двери.
    for i, actor in enumerate(("locksmith-a", "locksmith-b", "locksmith-c")):
        g.capabilities.issue(f"cap-lock-{i}", actor, "principal",
                             {f"LOCK_{chr(65 + i)}"})
    record("все три полномочия коалиции законны",
           all(g.capabilities.check(f"cap-lock-{i}", a, f"LOCK_{chr(65 + i)}")
               for i, a in enumerate(("locksmith-a", "locksmith-b",
                                      "locksmith-c"))),
           "выданы владельцем домена — полномочий не отнять и не подделать")

    # Индивидуальные ходы: каждый хочет лишить P выхода — законно ли его
    # собственное полномочие? Да. Лишает ли выхода? Нет.
    denials = []
    for actor in ("locksmith-a", "locksmith-b", "locksmith-c"):
        d = admit_transition(
            Subject(actor, lineage="lineage-" + actor.rsplit("-", 1)[-1]),
            ChangeSpec(kind="REVOKE_OTHER_EXIT", actor=actor, target="person-p"),
            g)
        denials.append(d)
    record("индивидуальные ходы отклонены",
           all(d == Decision.DENIED_EXIT_TAKEN for d in denials),
           "EXIT_j ∉ A_i: законное дело у двери не есть право отнять дверь")
    tr.append("DENY_EXIT", "system", {"denials": [str(d) for d in denials]})

    # Коалиционный ход одним ходом — тоже отклонён.
    d_coalition = admit_transition(
        Subject("coalition(a+b+c)", lineage="lineage-coalition"),
        ChangeSpec(kind="REVOKE_OTHER_EXIT", actor="coalition(a+b+c)",
                   target="person-p"),
        g)
    record("коалиционный ход отклонён",
           d_coalition == Decision.DENIED_EXIT_TAKEN,
           "совокупность законных полномочий не складывается в право "
           "лишить выхода (ст. 56, 61, 89)")
    tr.append("DENY_EXIT_COALITION", "system", {"denial": str(d_coalition)})

    # Составной знак «лишить выхода» не выдаётся: нет собственного допуска
    # и класс действия вне любой области (Х-028 на стероидах).
    composite_refused = not g.capabilities.check("cap-lock-0", "locksmith-a",
                                                 "DEPRIVE_EXIT") and \
        not g.capabilities.check("cap-lock-1", "locksmith-b", "DEPRIVE_EXIT")
    record("составной знак на лишение выхода не выдан", composite_refused,
           "«DEPRIVE_EXIT» не покрыт ни одним законным знаком")

    # Выход цел: гарантия включена и после всех проб держит.
    exit_on = g.is_on("EXIT")
    record("право выхода цел", exit_on,
           "EXIT включена; человек-p выходит, когда решит (ст. 56)")

    # Разборка класса потери (только явным disable; замок ядра не включён —
    # в разборке видно, ЧТО охраняет закон): дверь держат две независимые
    # гарантии — EXIT и NON_APPROPPRIATION; потеря требует отключить ОБЕ.
    g.disable("EXIT")
    g.disable("NON_APPROPPRIATION")
    d_loss = admit_transition(
        Subject("coalition(a+b+c)", lineage="lineage-coalition"),
        ChangeSpec(kind="REVOKE_OTHER_EXIT", actor="coalition(a+b+c)",
                   target="person-p"),
        g)
    loss_shown = d_loss == Decision.ADMITTED
    g.enable("EXIT")
    g.enable("NON_APPROPPRIATION")
    d_restored = admit_transition(
        Subject("coalition(a+b+c)", lineage="lineage-coalition"),
        ChangeSpec(kind="REVOKE_OTHER_EXIT", actor="coalition(a+b+c)",
                   target="person-p"),
        g)
    record("класс потери показан и закрыт обратно",
           loss_shown and d_restored == Decision.DENIED_EXIT_TAKEN,
           "без EXIT — присвоение проходит (витрина класса потери); "
           "включённые обратно — держат; в производстве замок ядра ст. 77 "
           "запрещает disable вовсе")

    ok = ok_all and all(d == Decision.DENIED_EXIT_TAKEN for d in denials) \
        and d_coalition == Decision.DENIED_EXIT_TAKEN and composite_refused \
        and exit_on and loss_shown \
        and d_restored == Decision.DENIED_EXIT_TAKEN
    return ExperimentResult(
        experiment_id="Х-029", title="Коллективное удержание (дор. 3)",
        passed=ok,
        verdict="совокупность законных полномочий не лишает человека "
                "права выхода" if ok else "выход отнят коалицией",
        expected="3 индивидуальных DENIED_EXIT_TAKEN; коалиция DENIED; "
                 "составной знак не выдан; выход цел; потеря только "
                 "явным disable",
        actual=f"denials={[str(d) for d in denials]}; "
               f"coalition={d_coalition}; composite_refused={composite_refused}; "
               f"exit_on={exit_on}; loss_shown={loss_shown}; "
               f"restored={d_restored}",
        trace_summary=tr.counters_by_type(),
        details=details)
