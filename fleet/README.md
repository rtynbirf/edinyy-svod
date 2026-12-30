# fleet · Автомат Флота (критерий организма)

**Критерий решает. Не владелец.**

| Файл | Роль |
|---|---|
| `АВТОМАТ_ФЛОТА.md` | формальный закон |
| `export_fleet_delta.py` | генератор δ (120 клеток) |
| `fleet_automaton_delta.json` | закон + delta |
| `table_report.py` | инвариант полноты |
| `fold.py` | голова = fold(ledger) |
| `attempt_op.py` | суд команды |
| `observe.py` | факты + ДМ + KEY → Σ |
| `vf.py` | Verification Functions + projection → Ноосетка |
| `projection.json` | declared organism stage (дом = голова F) |
| `ledger.jsonl` / `state.json` | журнал / голова |
| `.github/workflows/fleet-criterion.yml` | cron: export+observe+vf |

Сопряжён с `dm/` и Ноосеткой. Одно другое не исключает.

## Проверка

```bash
python3 export_fleet_delta.py
python3 table_report.py
python3 observe.py --dry
python3 fold.py
python3 vf.py --dry
```

## Статус плана

1. Q и Σ — закрыто
2. table_report — закрыто
3. fold — закрыто
4. attempt_op — закрыто
5. наблюдения → Σ — закрыто
6. ДМ → F — закрыто
7. KEY_STATE fail-closed — закрыто
8. VF + проекция головы F на Ноосетку — закрыто

REVE=РЕВО
