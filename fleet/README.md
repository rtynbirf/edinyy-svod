# fleet · Автомат Флота (критерий организма)

**Критерий решает. Не владелец.**

| Файл | Роль |
|---|---|
| `АВТОМАТ_ФЛОТА.md` | формальный закон |
| `export_fleet_delta.py` | генератор полной матрицы δ (112 клеток) |
| `fleet_automaton_delta.json` | машиночитаемый закон (+ delta после export) |
| `table_report.py` | инвариант полноты (PASS/FAIL) |
| `fold.py` | голова = fold(ledger) |
| `attempt_op.py` | суд команды |
| `observe.py` | живые факты → Σ_obs → δ → ledger |
| `ledger.jsonl` | append-only журнал |
| `state.json` | текущая голова |
| `.github/workflows/fleet-criterion.yml` | cron 6ч: export + report + observe |

Сопряжён с `dm/` (ДМ-автомат) и Ноосеткой.  
Одно другое не исключает.

## Проверка

```bash
python3 export_fleet_delta.py
python3 table_report.py
python3 observe.py --dry
python3 fold.py
python3 attempt_op.py MEASURE --dry
python3 attempt_op.py PROMOTE --dry
```

## Статус плана

1. Q и Σ — закрыто
2. table_report / полнота — закрыто
3. fold — закрыто
4. attempt_op — закрыто
5. наблюдения CI/badge/plomba → Σ — закрыто (`observe.py` + workflow)

Следующий такт критерия: сопряжение с ДМ-вердиктами как наблюдениями; KEY_STATE из fail-closed секретов без раскрытия.

REVE=РЕВО
