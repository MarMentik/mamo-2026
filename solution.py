"""Прогноз месячных продаж SKU на 3 месяца вперёд.

Команды:
  python solution.py compare
      Сравнить стратегии на нескольких отложенных окнах (WAPE, медиана MASE, доля MASE<1).
  python solution.py validate --cutoff 2021-08 --strategy blend --output validation.csv
      Файл предсказаний для проверки скриптом evaluate_sku.py.
  python solution.py submit --strategy blend --output submission.csv
      Итоговый сабмит для Kaggle (декабрь 2021 — февраль 2022).

Данные читаются из data/train.csv и data/test.csv.
"""
import argparse

import numpy as np
import pandas as pd

import evaluate_sku as ev

SEED = 42
HORIZON = 3
np.random.seed(SEED)

STRATEGIES = [
    'seasonal_naive',   # baseline 1: как 12 месяцев назад
    'last',             # baseline 2: как в последнем месяце
    'mean12',           # baseline 3: среднее за последние 12 месяцев
    'median12',         # медиана за последние 12 месяцев (WAPE любит медиану)
    'seasonal_mean2',   # среднее того же месяца за два прошлых года
    'blend',            # 0.5 * (как 12 мес назад) + 0.5 * (медиана за 12 мес)
    'blend_winter',     # зимняя версия: 0.8 * сезонность + 0.2 * медиана (проверено на зимних окнах)
    'trend_seasonal',   # как 12 мес назад, умноженное на рост за год (ограничен 0.5..2)
]


def month_columns(table: pd.DataFrame) -> list:
    return [c for c in table.columns if c[:2] == '20']


def predict(values: np.ndarray, strategy: str) -> np.ndarray:
    """Строит прогноз на 3 месяца вперёд для каждого SKU.

    values: матрица история SKU x месяцы (последний столбец — последний известный месяц).
    Возвращает матрицу SKU x 3.
    """
    n, m = values.shape
    if m < 12:
        raise ValueError('Нужно минимум 12 месяцев истории.')

    if strategy == 'seasonal_naive':
        return values[:, m - 12:m - 12 + HORIZON].copy()

    if strategy == 'last':
        return np.repeat(values[:, -1:], HORIZON, axis=1)

    if strategy == 'mean12':
        level = values[:, -12:].mean(axis=1, keepdims=True)
        return np.repeat(level, HORIZON, axis=1)

    if strategy == 'median12':
        level = np.median(values[:, -12:], axis=1, keepdims=True)
        return np.repeat(level, HORIZON, axis=1)

    if strategy == 'seasonal_mean2':
        recent = values[:, m - 12:m - 12 + HORIZON]
        if m >= 24:
            older = values[:, m - 24:m - 24 + HORIZON]
            return (recent + older) / 2
        return recent.copy()

    if strategy == 'blend':
        seasonal = values[:, m - 12:m - 12 + HORIZON]
        level = np.median(values[:, -12:], axis=1, keepdims=True)
        return 0.5 * seasonal + 0.5 * level

    if strategy == 'blend_winter':
        seasonal = values[:, m - 12:m - 12 + HORIZON]
        level = np.median(values[:, -12:], axis=1, keepdims=True)
        return 0.8 * seasonal + 0.2 * level

    if strategy == 'trend_seasonal':
        seasonal = values[:, m - 12:m - 12 + HORIZON].copy()
        if m >= 18:
            now = values[:, -6:].sum(axis=1)
            year_ago = values[:, m - 18:m - 12].sum(axis=1)
            ratio = np.divide(now, year_ago, out=np.ones(n), where=year_ago > 0)
            ratio = np.clip(ratio, 0.5, 2.0)
            return seasonal * ratio[:, None]
        return seasonal

    raise ValueError(f'Неизвестная стратегия: {strategy}')


def make_predictions(history: pd.DataFrame, ids: pd.Series, skus: pd.Series,
                     months: pd.Series, strategy: str, clip: bool) -> pd.DataFrame:
    """Собирает таблицу id,prediction для произвольного набора строк SKU-месяц."""
    history_months = month_columns(history)
    values = history[history_months].to_numpy(dtype=float)
    preds = predict(values, strategy)
    if clip:
        preds = np.maximum(preds, 0)

    sku_to_row = {sku: i for i, sku in enumerate(history['sku'])}
    target_months = sorted(months.unique())
    month_to_col = {month: j for j, month in enumerate(target_months)}
    result = [
        preds[sku_to_row[sku], month_to_col[month]]
        for sku, month in zip(skus, months)
    ]
    return pd.DataFrame({'id': ids.to_numpy(), 'prediction': result})


def load_train() -> pd.DataFrame:
    return pd.read_csv('data/train.csv')


def cmd_compare(_args) -> None:
    train = load_train()
    cutoffs = ['2020-10', '2021-02', '2021-05', '2021-08']
    rows = []
    for cutoff in cutoffs:
        history, actuals = ev.split_history(train, cutoff)
        skus = actuals['id'].str.split('_').str[0].astype(int)
        months = actuals['id'].str.split('_').str[1]
        for strategy in STRATEGIES:
            for clip in (False, True):
                sub = make_predictions(history, actuals['id'], skus, months, strategy, clip)
                evaluation = ev.build_evaluation(actuals, sub)
                wape = ev.compute_wape(
                    evaluation['actual'].to_numpy(dtype=float),
                    evaluation['prediction'].to_numpy(dtype=float),
                )
                mase = ev.compute_mase_per_sku(history, evaluation)
                rows.append({
                    'cutoff': cutoff, 'strategy': strategy, 'clip': clip,
                    'WAPE': round(wape, 4),
                    'medMASE': round(float(mase.median()), 4),
                    'MASE<1': round(float((mase < 1).mean()), 3),
                })
    table = pd.DataFrame(rows)
    print(table.to_string(index=False))
    print('\nСреднее по окнам (WAPE):')
    summary = table.groupby(['strategy', 'clip'])['WAPE'].mean().round(4)
    print(summary.sort_values().to_string())


def cmd_validate(args) -> None:
    train = load_train()
    history, actuals = ev.split_history(train, args.cutoff)
    skus = actuals['id'].str.split('_').str[0].astype(int)
    months = actuals['id'].str.split('_').str[1]
    sub = make_predictions(history, actuals['id'], skus, months, args.strategy, args.clip)
    sub.to_csv(args.output, index=False)
    print(f'Записано {len(sub)} строк в {args.output}')


def cmd_submit(args) -> None:
    train = load_train()
    test = pd.read_csv('data/test.csv')
    sub = make_predictions(train, test['id'], test['sku'], test['month'], args.strategy, args.clip)
    sub.to_csv(args.output, index=False)
    print(f'Записано {len(sub)} строк в {args.output}')


def main() -> None:
    parser = argparse.ArgumentParser(description='Прогноз продаж SKU на 3 месяца.')
    commands = parser.add_subparsers(dest='command', required=True)

    commands.add_parser('compare', help='Сравнить стратегии на отложенных окнах.')

    p_validate = commands.add_parser('validate', help='Файл для проверки evaluate_sku.py.')
    p_validate.add_argument('--cutoff', required=True)
    p_validate.add_argument('--strategy', choices=STRATEGIES, default='blend')
    p_validate.add_argument('--clip', action='store_true', help='Обрезать отрицательные прогнозы до нуля.')
    p_validate.add_argument('--output', default='validation.csv')

    p_submit = commands.add_parser('submit', help='Итоговый сабмит для Kaggle.')
    p_submit.add_argument('--strategy', choices=STRATEGIES, default='blend')
    p_submit.add_argument('--clip', action='store_true')
    p_submit.add_argument('--output', default='submission.csv')

    args = parser.parse_args()
    {'compare': cmd_compare, 'validate': cmd_validate, 'submit': cmd_submit}[args.command](args)


if __name__ == '__main__':
    main()