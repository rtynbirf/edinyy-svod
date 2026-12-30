# fleet · Автомат Флота (критерий организма)

**Критерий решает. Не владелец.**

| Файл | Роль |
|---|---|
| `АВТОМАТ_ФЛОТА.md` | формальный закон |
| `export_fleet_delta.py` | генератор полной матрицы δ (112 клеток) |
| `fleet_automaton_delta.json` | машиночитаемый закон (+ delta после export) |
| `table_report.py` | инвариант полноты (PASS/FAIL) |
| `fold.py` | голова = fold(ledger) |
| `attempt_op.py` | суд команды (attempt_op) |
| `ledger.jsonl` | append-only журнал |
| `state.json` | текущая голова |

Сопряжён с `dm/` (ДМ-автомат) и Ноосеткой.  
Одно другое не исключает.

## Проверка

```bash
python3 export_fleet_delta.py
python3 table_report.py
python3 fold.py
python3 attempt_op.py MEASURE --dry
python3 attempt_op.py PROMOTE --dry
```

## Статус плана

1. Зафиксировать Q и Σ — сделано
2. table_report / полнота — сделано
3. fold журнала — сделано
4. attempt_op — сделано
5. наблюдения CI/badge/plomba/key → живые символы Σ — следующий такт

REVE=РЕВО
