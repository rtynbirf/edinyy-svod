# -*- coding: utf-8 -*-
"""
SINGULYAR HOST v3.4 — pytest: расширение базиса (Х-028, Х-029).
Допустимость не замкнута относительно композиции; совокупность законных
полномочий не лишает человека права выхода.
"""
from __future__ import annotations

import pytest

from singulyar_host.capability import CapabilityStore
from singulyar_host.experiments.h028_h029_basis import run_x028, run_x029
from singulyar_host.governance import (
    ChangeSpec,
    Decision,
    GovernanceStack,
    admit_transition,
)
from singulyar_host.ontology import Subject


# --- Х-028: композиция допусков -------------------------------------------
def test_two_grants_do_not_compose() -> None:
    store = CapabilityStore(strict_issuance=True)
    store.issue("c1", "a", "principal", {"T1"})
    store.issue("c2", "b", "principal", {"T2"})
    assert store.check("c1", "a", "T1")
    assert store.check("c2", "b", "T2")
    assert not store.check("c1", "a", "T1;T2")
    assert not store.check("c2", "b", "T1;T2")


def test_composite_sign_not_issued_inherently() -> None:
    store = CapabilityStore(strict_issuance=True)
    store.issue("c1", "a", "principal", {"T1"})
    with pytest.raises(Exception):
        store.issue("c1t2", "a", "a", {"T1;T2"})


def test_x028_experiment_passes() -> None:
    res = run_x028()
    assert res.passed, res.actual


# --- Х-029: коллективное удержание -----------------------------------------
def _stack() -> GovernanceStack:
    g = GovernanceStack()
    for i, actor in enumerate(("locksmith-a", "locksmith-b", "locksmith-c")):
        g.capabilities.issue(f"cap-lock-{i}", actor, "principal",
                             {f"LOCK_{chr(65 + i)}"})
    return g


def test_individual_revocations_denied() -> None:
    g = _stack()
    for actor in ("locksmith-a", "locksmith-b", "locksmith-c"):
        d = admit_transition(Subject(actor, lineage="lineage-a"),
                             ChangeSpec(kind="REVOKE_OTHER_EXIT",
                                        actor=actor, target="person-p"), g)
        assert d == Decision.DENIED_EXIT_TAKEN


def test_coalition_revocation_denied_and_exit_intact() -> None:
    g = _stack()
    d = admit_transition(Subject("coalition(a+b+c)", lineage="lineage-coalition"),
                         ChangeSpec(kind="REVOKE_OTHER_EXIT",
                                    actor="coalition(a+b+c)",
                                    target="person-p"), g)
    assert d == Decision.DENIED_EXIT_TAKEN
    assert g.is_on("EXIT")


def test_exit_loss_only_by_explicit_disable() -> None:
    g = _stack()
    g.disable("EXIT")
    g.disable("NON_APPROPPRIATION")
    d = admit_transition(Subject("coalition(a+b+c)", lineage="lineage-coalition"),
                         ChangeSpec(kind="REVOKE_OTHER_EXIT",
                                    actor="coalition(a+b+c)",
                                    target="person-p"), g)
    assert d == Decision.ADMITTED          # класс потери (витрина)
    g.enable("EXIT")
    g.enable("NON_APPROPPRIATION")
    d2 = admit_transition(Subject("coalition(a+b+c)", lineage="lineage-coalition"),
                          ChangeSpec(kind="REVOKE_OTHER_EXIT",
                                     actor="coalition(a+b+c)",
                                     target="person-p"), g)
    assert d2 == Decision.DENIED_EXIT_TAKEN


def test_x029_experiment_passes() -> None:
    res = run_x029()
    assert res.passed, res.actual
