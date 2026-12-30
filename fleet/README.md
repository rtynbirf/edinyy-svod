# fleet · Автомат Флота (критерий организма)

**Критерий решает. Не владелец.**

| Файл | Роль |
|---|---|
| `export_fleet_delta.py` | δ (120 клеток) |
| `table_report.py` | инвариант полноты |
| `observe.py` | факты + ДМ + KEY → Σ |
| `attempt_op.py` | суд команды |
| `fold.py` | голова = fold(ledger) |
| `vf.py` | VF + projection → Ноосетка |
| `cycle.py` | observe→vf→δ-RECONCILE + VF_WORLDS |
| `projection.json` | declared organism stage |
| `ledger.jsonl` / `state.json` | журнал / голова |

## Проверка

```bash
python3 export_fleet_delta.py
python3 table_report.py
python3 cycle.py --dry
python3 fold.py
```

## Статус плана

1–8 закрыты ранее  
9. авто-RECONCILE только по δ при drift — закрыто (`cycle.py`)  
10. VF_WORLDS (выборка noo-manifest) — закрыто

REVE=РЕВО
