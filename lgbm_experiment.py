"""Эксперимент: LightGBM на лагах против blend_winter. Отклонён валидацией (зима 0.3956 против 0.3041), оставлен как запись попытки. В воспроизведение по README не входит."""
import numpy as np
import pandas as pd
import lightgbm as lgb

import evaluate_sku as ev
from solution import month_columns, make_predictions

np.random.seed(42)
train = pd.read_csv('data/train.csv')
months = month_columns(train)
V = train[months].to_numpy(float)
n, T = V.shape
NAMES = ['lag1', 'lag2', 'lag3', 'lag6', 'lag12', 'mean3', 'mean6', 'mean12', 'med12', 'month']


def feats(t):
    cols = [V[:, t - L + 1] for L in (1, 2, 3, 6, 12)]
    cols.append(V[:, t - 2:t + 1].mean(axis=1))
    cols.append(V[:, t - 5:t + 1].mean(axis=1))
    cols.append(V[:, t - 11:t + 1].mean(axis=1))
    cols.append(np.median(V[:, t - 11:t + 1], axis=1))
    cols.append(np.full(n, (t % 12) + 1))
    return np.stack(cols, axis=1)


F = {t: feats(t) for t in range(11, T)}
CUTOFFS = ['2020-11', '2020-12', '2021-01', '2020-10', '2021-02', '2021-05', '2021-08']
rows = []
importances = None
for cutoff in CUTOFFS:
    C = months.index(cutoff)
    history, actuals = ev.split_history(train, cutoff)
    skus = actuals['id'].str.split('_').str[0].astype(int)
    mns = actuals['id'].str.split('_').str[1]
    mpos = {mo: j for j, mo in enumerate(sorted(mns.unique()))}
    srow = {s: i for i, s in enumerate(history['sku'])}
    preds = np.zeros((n, 3))
    for h in (1, 2, 3):
        ts = list(range(11, C - h + 1))
        X = np.concatenate([F[t] for t in ts])
        y = np.concatenate([V[:, t + h] for t in ts])
        dtrain = lgb.Dataset(X, label=y)
        params = {'objective': 'regression_l1', 'learning_rate': 0.05, 'num_leaves': 31,
                  'seed': 42, 'num_threads': 1, 'verbose': -1}
        model = lgb.train(params, dtrain, num_boost_round=300)
        for j, t in enumerate(range(C + 1 - h, C + 4 - h)):
            preds[:, j] = model.predict(F[t])
        if cutoff == '2021-08' and h == 1:
            importances = model.feature_importance(importance_type='gain')
    preds = np.maximum(preds, 0)
    sub = actuals[['id']].copy()
    sub['prediction'] = [preds[srow[s], mpos[mo]] for s, mo in zip(skus, mns)]
    e = ev.build_evaluation(actuals, sub)
    w_lgb = ev.compute_wape(e['actual'].to_numpy(float), e['prediction'].to_numpy(float))
    m = ev.compute_mase_per_sku(history, e)
    bw = make_predictions(history, actuals['id'], skus, mns, 'blend_winter', True)
    eb = ev.build_evaluation(actuals, bw)
    w_bw = ev.compute_wape(eb['actual'].to_numpy(float), eb['prediction'].to_numpy(float))
    rows.append({'cutoff': cutoff, 'lgbm': round(w_lgb, 4), 'blend_winter': round(w_bw, 4),
                 'medMASE_lgbm': round(float(m.median()), 4), 'MASE<1_lgbm': round(float((m < 1).mean()), 3)})
    print(rows[-1], flush=True)

df = pd.DataFrame(rows)
print('\nзима среднее: lgbm', round(df.iloc[:3]['lgbm'].mean(), 4),
      '| blend_winter', round(df.iloc[:3]['blend_winter'].mean(), 4))
print('все окна среднее: lgbm', round(df['lgbm'].mean(), 4),
      '| blend_winter', round(df['blend_winter'].mean(), 4))
if importances is not None:
    print('\nважность признаков (h=1, cutoff 2021-08):')
    for name, imp in sorted(zip(NAMES, importances), key=lambda x: -x[1]):
        print(f'  {name:8s} {imp}')
