# Прогноз месячных продаж SKU (ТюмГУ, МАМО, осень 2026)

Прогноз продаж 1656 товаров на декабрь 2021 - февраль 2022 по истории с января 2019 по ноябрь 2021.

## Воспроизведение (Linux, CPU, около минуты)

Проверяющий кладёт файлы данных в `data/train.csv` и `data/test.csv`.

Нужен Python 3.9-3.12 (версии библиотек ниже собраны под этот диапазон).
Если `python3` в системе новее, возьмите интерпретатор из диапазона: `python3.12`, `python3.11`, `python3.10` или `python3.9`.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python solution.py submit --strategy blend_winter --clip --output submission.csv
```

На выходе `submission.csv` (4968 строк, столбцы `id,prediction`).
Итоговая стратегия `blend_winter` (0.8 сезонности + 0.2 медианы): тестовый период зимний,
на зимних окнах она лучше чистой сезонности. Версия `blend` (0.5/0.5) сохранена для сравнения.
Случайных элементов в решении нет, `np.random.seed(42)` зафиксирован.

Проверено в чистой папке (новый venv, установка с нуля, запуск по этой инструкции):
32 секунды на CPU, итоговый файл совпадает с загруженным на Kaggle байт в байт.

## Проверка на отложенных месяцах

```bash
.venv/bin/python solution.py validate --cutoff 2021-08 --strategy blend --clip --output validation.csv
.venv/bin/python evaluate_sku.py --train data/train.csv --submission validation.csv --cutoff 2021-08
```

Ожидаемо: WAPE 0.2759, медиана MASE 0.7894, доля SKU с MASE < 1 62.3%.

Зимнее окно итоговой версии:

```bash
.venv/bin/python solution.py validate --cutoff 2020-11 --strategy blend_winter --clip --output validation_winter.csv
.venv/bin/python evaluate_sku.py --train data/train.csv --submission validation_winter.csv --cutoff 2020-11
```

Ожидаемо: WAPE 0.2956, медиана MASE 0.6187, доля SKU с MASE < 1 73.9%.

Сравнение всех стратегий на четырёх окнах (2020-10, 2021-02, 2021-05, 2021-08):

```bash
.venv/bin/python solution.py compare
```

## Структура

- `solution.py` - стратегии прогноза, валидация, генерация сабмита;
- `evaluate_sku.py` - скрипт преподавателя для расчёта WAPE и MASE;
- `REPORT.md` - отчёт: анализ данных, валидация, модели, метрики, выводы;
- `requirements.txt` - зафиксированные версии библиотек;
- `data/` - данные (в репозиторий не входят, лицензия курса).
