# fleet · Автомат Флота (критерий организма)

**Критерий решает. Не владелец.**

| Файл | Роль |
|---|---|
| `АВТОМАТ_ФЛОТА.md` | формальный закон |
| `export_fleet_delta.py` | генератор полной матрицы δ (120 клеток, v0.4) |
| `fleet_automaton_delta.json` | машиночитаемый закон (+ delta после export) |
| `table_report.py` | инвариант полноты |
| `fold.py` | голова = fold(ledger) |
| `attempt_op.py` | суд команды |
| `observe.py` | факты + ДМ + KEY_STATE → Σ → δ → ledger |
| `ledger.jsonl` / `state.json` | журнал / голова |
| `.github/workflows/fleet-criterion.yml` | cron: export + report + observe |

Сопряжён с `dm/` и Ноосеткой. Одно другое не исключает.

## Проверка

```bash
python3 export_fleet_delta.py
python3 table_report.py
python3 observe.py --dry
python3 fold.py
```

## Статус плана

1. Q и Σ — закрыто
2. table_report — закрыто
3. fold — закрыто
4. attempt_op — закрыто
5. наблюдения CI/badge/plomba → Σ — закрыто
6. ДМ-вердикты → наблюдения F — закрыто (`DM_PODMENA`, drift по gaps)
7. KEY_STATE fail-closed (без раскрытия материала) — закрыто

Живой такт (пример): `PLOMBA_STATE → DEGRADED`, `open_gaps → DRIFT → RECONCILE`.

REVE=РЕВО
