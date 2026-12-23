"""Графики для отчета и презентации. Нужен matplotlib (не входит в обязательное воспроизведение сабмита).
Запуск: .venv/bin/python make_charts.py  -> charts/*.png
"""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import evaluate_sku as ev
from solution import month_columns, make_predictions, predict

np.random.seed(42)
BLACK, GRAY, LIGHT = '#111111', '#8c8c8c', '#d9d9d9'
plt.rcParams.update({'font.size': 11, 'axes.edgecolor': BLACK, 'axes.labelcolor': BLACK,
                     'text.color': BLACK, 'xtick.color': BLACK, 'ytick.color': BLACK,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'figure.facecolor': 'white', 'axes.facecolor': 'white'})
os.makedirs('charts', exist_ok=True)
train = pd.read_csv('data/train.csv')
months = month_columns(train)
V = train[months].to_numpy(float)
n, T = V.shape
MAIN = ['2020-10', '2021-02', '2021-05', '2021-08']
WINTER = ['2020-11', '2020-12', '2021-01']


def wape_at(cutoff, strategy, weight=None):
    history, actuals = ev.split_history(train, cutoff)
    skus = actuals['id'].str.split('_').str[0].astype(int)
    mns = actuals['id'].str.split('_').str[1]
    if weight is None:
        sub = make_predictions(history, actuals['id'], skus, mns, strategy, True)
    else:
        Hv = history[month_columns(history)].to_numpy(float)
        m = Hv.shape[1]
        seasonal = Hv[:, m - 12:m - 9]
        level = np.median(Hv[:, -12:], axis=1, keepdims=True)
        P = np.maximum(weight * seasonal + (1 - weight) * level, 0)
        mpos = {mo: j for j, mo in enumerate(sorted(mns.unique()))}
        srow = {s: i for i, s in enumerate(history['sku'])}
        sub = actuals[['id']].copy()
        sub['prediction'] = [P[srow[s], mpos[mo]] for s, mo in zip(skus, mns)]
    e = ev.build_evaluation(actuals, sub)
    return ev.compute_wape(e['actual'].to_numpy(float), e['prediction'].to_numpy(float)), history, actuals, e


def save(fig, name):
    fig.savefig(f'charts/{name}.png', dpi=150, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('charts/' + name + '.png')


# 1. товар 0: история и прогноз
v = V[0]
pw = predict(V, 'blend_winter')[0]
pb = predict(V, 'blend')[0]
med = np.median(v[-12:])
fig, ax = plt.subplots(figsize=(9, 4.2))
x = np.arange(T)
ax.plot(x, v, color=BLACK, lw=1.4, marker='.', ms=4, label='история')
xf = np.arange(T - 1, T + 3)
ax.plot(xf, np.r_[v[-1], pw], color=BLACK, lw=1.4, ls='--', marker='o', mfc='white', label='зимняя смесь 0.8/0.2 (итог)')
ax.plot(xf, np.r_[v[-1], pb], color=GRAY, lw=1.2, ls=':', marker='s', mfc='white', ms=4, label='общая смесь 0.5/0.5')
ax.axhline(med, color=GRAY, lw=1, ls='-.')
ax.text(0.5, med + 12, f'медиана 12 мес = {med}', color=GRAY, fontsize=9)
ax.axvspan(T - 0.5, T + 2.5, color=LIGHT, alpha=0.35, zorder=0)
ax.set_xticks(list(range(0, T, 6)) + [T, T + 1, T + 2])
ax.set_xticklabels([months[i] for i in range(0, T, 6)] + ['2021-12', '2022-01', '2022-02'], rotation=45, ha='right', fontsize=8)
ax.set_ylabel('продажи, ШТ')
ax.set_title('Пример: история товара и прогноз на три месяца', loc='left', fontweight='bold')
ax.legend(frameon=False, fontsize=9)
save(fig, 'sku0_forecast')

# 2. WAPE по основным окнам, среднее
strats = ['seasonal_naive', 'last', 'mean12', 'median12', 'seasonal_mean2', 'blend', 'blend_winter', 'trend_seasonal']
vals = [np.mean([wape_at(c, s)[0] for c in MAIN]) for s in strats]
fig, ax = plt.subplots(figsize=(9, 4.2))
colors = [BLACK if s == 'blend_winter' else (GRAY if s in ('seasonal_naive', 'last', 'mean12') else LIGHT) for s in strats]
bars = ax.bar(range(len(strats)), vals, color=colors, edgecolor=BLACK, lw=0.8)
for i, b in enumerate(bars):
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.006, f'{vals[i]:.3f}', ha='center', fontsize=9)
ru = {'seasonal_naive': 'как год назад', 'last': 'как посл. месяц', 'mean12': 'среднее 12',
      'median12': 'медиана 12', 'seasonal_mean2': 'сезон. 2 года', 'blend': 'смесь 0.5',
      'blend_winter': 'зимняя смесь', 'trend_seasonal': 'сезон.×рост'}
ax.set_xticks(range(len(strats)))
ax.set_xticklabels([ru[s] for s in strats], rotation=30, ha='right', fontsize=9)
ax.set_ylabel('WAPE (среднее по 4 окнам)')
ax.set_ylim(0, 0.5)
ax.set_title('Стратегии на основных окнах: черное - итог, серое - baseline', loc='left', fontweight='bold')
save(fig, 'wape_main')

# 3. зимние окна
fig, ax = plt.subplots(figsize=(9, 4.2))
width = 0.26
for k, (s, c, lab) in enumerate([('seasonal_naive', LIGHT, 'сезонный эталон'),
                                 ('blend', GRAY, 'общая смесь 0.5/0.5'),
                                 ('blend_winter', BLACK, 'итог: зимняя смесь')]):
    vals = [wape_at(c, s)[0] for c in WINTER]
    pos = np.arange(3) + (k - 1) * width
    ax.bar(pos, vals, width, color=c, edgecolor=BLACK, lw=0.8, label=lab)
    for p, val in zip(pos, vals):
        ax.text(p, val + 0.006, f'{val:.3f}', ha='center', fontsize=8)
ax.set_xticks(range(3))
ax.set_xticklabels([f'сегодня {c}' for c in WINTER])
ax.set_ylabel('WAPE')
ax.set_ylim(0, 0.46)
ax.set_title('Зимние окна: итог лучше всех трёх эталонов на каждом окне', loc='left', fontweight='bold')
ax.text(2, 0.435, 'серая - наша общая версия:\nна янв-2021 она чуть лучше итога', fontsize=8, color=GRAY, ha='center')
ax.legend(frameon=False, fontsize=9, loc='upper left')
save(fig, 'wape_winter')

# 4. подбор веса
ws = [0, 0.25, 0.4, 0.5, 0.6, 0.75, 1]
main_vals = [np.mean([wape_at(c, None, w)[0] for c in MAIN]) for w in ws]
ww = [0.7, 0.8, 0.9]
win_vals = [np.mean([wape_at(c, None, w)[0] for c in WINTER]) for w in ww]
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.plot(ws, main_vals, color=BLACK, marker='o', lw=1.4, label='среднее по 4 основным окнам')
ax.plot(ww, win_vals, color=GRAY, marker='s', lw=1.4, ls='--', label='среднее по 3 зимним окнам')
ax.axvline(0.5, color=LIGHT, lw=1)
ax.axvline(0.8, color=LIGHT, lw=1)
ax.annotate('выбрано 0.5\n(общая версия)', (0.5, main_vals[3]), textcoords='offset points', xytext=(10, 20), fontsize=9)
ax.annotate('выбрано 0.8\n(зимняя версия)', (0.8, win_vals[1]), textcoords='offset points', xytext=(10, -30), fontsize=9)
ax.set_xlabel('вес сезонности в смеси')
ax.set_ylabel('WAPE')
ax.set_title('Подбор веса: минимум плоский, зима требует больше сезонности', loc='left', fontweight='bold')
ax.legend(frameon=False, fontsize=9)
save(fig, 'weight_sweep')

# 5. распределение MASE на зимнем окне
w, history, actuals, e = wape_at('2020-11', 'blend_winter')
mase = ev.compute_mase_per_sku(history, e)
w2, history2, actuals2, e2 = wape_at('2020-11', 'seasonal_naive')
mase_s = ev.compute_mase_per_sku(history2, e2)
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.hist(np.clip(mase.values, 0, 3), bins=np.linspace(0, 3, 31), color=LIGHT, edgecolor=BLACK, lw=0.8)
ax.axvline(1, color=BLACK, lw=1.4, ls='--')
ax.text(1.05, ax.get_ylim()[1] * 0.85, 'MASE = 1\n(наивный сезонный)', fontsize=9)
ax.axvline(mase.median(), color=BLACK, lw=1.2, ls=':')
ax.text(mase.median() - 0.06, ax.get_ylim()[1] * 0.6, f'наш {mase.median():.4f}', fontsize=9, ha='right')
ax.axvline(mase_s.median(), color=GRAY, lw=1.4, ls=':')
ax.text(mase_s.median() + 0.06, ax.get_ylim()[1] * 0.75, f'сезонный {mase_s.median():.4f}', fontsize=9, color=GRAY)
ax.set_xlabel('MASE по товару (обрезано на 3)')
ax.set_ylabel('число товаров')
ax.set_title(f'Зимнее окно: медиана MASE {mase.median():.4f}, лучше наивного {(mase < 1).mean():.1%} товаров', loc='left', fontweight='bold')
save(fig, 'mase_hist')

# 6. масштабы товаров
med_sku = np.median(V, axis=1)
top10 = np.argsort(V.sum(axis=1))[::-1][:10]
share = V[top10].sum() / V.sum()
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.hist(np.log10(np.maximum(med_sku, 1)), bins=30, color=LIGHT, edgecolor=BLACK, lw=0.8)
ax.set_xlabel('log10 медианных месячных продаж товара')
ax.set_ylabel('число товаров')
ax.set_title(f'Масштабы несопоставимы: топ-10 товаров дают {share:.1%} всех продаж', loc='left', fontweight='bold')
save(fig, 'scale_hist')

# 7. сезонный профиль (взвешен по объему, устойчив к редким продажам)
tot = V.sum(axis=1)
share = V / np.maximum(tot, 1)[:, None]
prof = np.array([share[:, t::12].sum() for t in range(12)])
prof = prof / prof.mean()
med_sku = np.median(V, axis=1)
winter_idx = [i for i, m in enumerate(months) if m[5:] in ('12', '01', '02')]
win_mean = V[:, winter_idx].mean(axis=1)
ok = med_sku > 0
below = (win_mean[ok] < med_sku[ok]).mean()
fig, ax = plt.subplots(figsize=(9, 4.2))
ax.plot(range(1, 13), prof, color=BLACK, marker='o', lw=1.4)
for m in (1, 2, 12):
    ax.axvspan(m - 0.4, m + 0.4, color=LIGHT, alpha=0.5, zorder=0)
ax.axhline(1, color=GRAY, lw=1, ls='-.')
ax.text(3.1, 1.03, 'годовой уровень = 1', color=GRAY, fontsize=9)
ax.set_xticks(range(1, 13))
ax.set_xlabel('месяц года')
ax.set_ylabel('объем месяца / средний месяц')
ax.set_title(f'Сезонный профиль по объему: зима ниже уровня у {below:.1%} продающих товаров (полосы)', loc='left', fontweight='bold')
save(fig, 'season_profile')

# 8. Kaggle Public и Private
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
pub = [('blend_winter', 0.38577), ('seasonal', 0.40110), ('last', 0.48087), ('mean12', 0.57439)]
priv = [('blend_winter', 0.35422), ('seasonal', 0.35507)]
for ax, data, title in [(axes[0], pub, 'Public (30% строк)'), (axes[1], priv, 'Private (70% строк, итог)')]:
    cols = [BLACK if k == 'blend_winter' else LIGHT for k, _ in data]
    bars = ax.bar(range(len(data)), [v for _, v in data], color=cols, edgecolor=BLACK, lw=0.8)
    for b, (k, v) in zip(bars, data):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.008, f'{v:.5f}', ha='center', fontsize=8)
    ru = {'blend_winter': 'наш итог', 'seasonal': 'сезонный', 'last': 'посл. месяц', 'mean12': 'среднее 12'}
    ax.set_xticks(range(len(data)))
    ax.set_xticklabels([ru[k] for k, _ in data], rotation=20, ha='right', fontsize=9)
    ax.set_ylim(0, 0.65)
    ax.set_title(title, loc='left', fontweight='bold', fontsize=11)
axes[1].annotate('запас 0.00085', (0.5, 0.58), fontsize=9, ha='center', color=GRAY)
fig.suptitle('WAPE на Kaggle: итоговая версия ниже всех baseline', x=0.02, ha='left', fontweight='bold')
fig.tight_layout(rect=(0, 0, 1, 0.94))
save(fig, 'kaggle_results')

# 9. прогноз против факта на зимнем окне
pred = e['prediction'].to_numpy(float)
act = e['actual'].to_numpy(float)
fig, ax = plt.subplots(figsize=(6.5, 5))
ax.scatter(act, pred, s=8, color=BLACK, alpha=0.35, lw=0)
lim = [1, max(act.max(), pred.max()) * 1.2]
ax.plot(lim, lim, color=GRAY, lw=1.2, ls='--')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xlabel('факт (лог)')
ax.set_ylabel('прогноз (лог)')
ax.set_title('Зимнее окно: прогноз против факта, пунктир - идеал', loc='left', fontweight='bold')
save(fig, 'scatter_winter')

print('готово')
