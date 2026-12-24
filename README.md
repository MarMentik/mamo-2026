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

## Запуск с нуля при проверке

Этот раздел показывает полный путь: новая папка, получение кода из GitHub,
добавление данных, установка библиотек и создание итогового файла.
Команды выполнять по одной, дожидаясь окончания каждой.

### Вариант для Linux

Проверяющий создаёт рабочую папку, клонирует репозиторий и кладёт данные в `data/`:

```bash
git clone https://github.com/MarMentik/mamo-2026.git mamo-demo
cd mamo-demo
mkdir -p data
# Проверяющий копирует сюда свои train.csv и test.csv:
# data/train.csv и data/test.csv
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
time .venv/bin/python solution.py submit --strategy blend_winter --clip --output submission.csv
```

Если системный `python3` новее 3.12, вместо него использовать доступный
`python3.12`, `python3.11`, `python3.10` или `python3.9`.

Ожидаемая строка после запуска:

```text
Записано 4968 строк в submission.csv
```

Эталонный `submission.csv` закоммичен в репозиторий: он байт в байт совпадает с файлом,
загруженным на Kaggle и участвующим в итоговом рейтинге. Проверка воспроизводимости:

```bash
git status --short
```

После запуска вывод должен быть пустым: свежий файл совпал с эталоном.
Если положить в папку `submission.csv`, скачанный с Kaggle (итоговая посылка),
`git status --short` снова должен быть пустым — изменения не найдены, проверка успешна.

### Вариант для macOS студента

На этом Mac команда `python3` может указывать на Python 3.15, под который нет
готовых пакетов зафиксированных версий. Поэтому окружение создаётся через
`/usr/bin/python3` (Python 3.9). Данные для репетиции берутся из рабочей папки курса.
При официальной проверке данные предоставляет проверяющий.

```bash
cd ~/Desktop
git clone https://github.com/MarMentik/mamo-2026.git mamo-demo
cd mamo-demo
mkdir -p data
cp ~/Desktop/Учеба/МАМО/data/train.csv data/
cp ~/Desktop/Учеба/МАМО/data/test.csv data/
/usr/bin/python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
time .venv/bin/python solution.py submit --strategy blend_winter --clip --output submission.csv
git status --short   # вывод должен быть пустым: файл совпал с эталоном из репозитория
```

Если папка `mamo-demo` уже существует, использовать другое имя, например
`mamo-demo2`, в командах `git clone` и `cd`.

Ожидаемый результат:

```text
Записано 4968 строк в submission.csv
```

и пустой вывод `git status --short` (изменений нет).

Установка занимает около минуты, сам прогноз считается меньше секунды.
Во время установки можно отвечать на вопросы по решению. После получения файла
можно дополнительно показать локальную проверку метрик из следующего раздела.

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
- `submission.csv` - эталонный итоговый файл (blend_winter + clip), совпадает с загруженным на Kaggle;
- `evaluate_sku.py` - скрипт преподавателя для расчёта WAPE и MASE;
- `REPORT.md` - отчёт: анализ данных, валидация, модели, метрики, выводы;
- `ПРЕЗЕНТАЦИЯ.pdf` - презентация к защите (10 слайдов);
- `charts/` - графики к отчёту;
- `requirements.txt` - зафиксированные версии библиотек;
- `data/` - данные (в репозиторий не входят, лицензия курса).
