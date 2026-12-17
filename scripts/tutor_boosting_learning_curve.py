"""Worksheet E.3: prespecified learning rates, staged train/validation losses."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import pandas as pd
import sklearn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import log_loss, roc_auc_score
from demo_ensemble import load, SEED

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results/wdbc/E3_boosting_curves'
RATES = (0.03, 0.1, 0.3)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, valid, features, label, _ = load('wdbc')
    X, y, Xv, yv = train[features], train[label], valid[features], valid[label]
    rows, summary = [], []
    for rate in RATES:
        model = GradientBoostingClassifier(learning_rate=rate, n_estimators=300,
                                          max_depth=3, random_state=SEED)
        model.fit(X, y)
        for stage, (pt, pv) in enumerate(zip(model.staged_predict_proba(X), model.staged_predict_proba(Xv)), 1):
            train_loss = log_loss(y, pt, labels=[0, 1])
            valid_loss = log_loss(yv, pv, labels=[0, 1])
            # Independent formula check, with sklearn-equivalent clipping.
            p = np.clip(pv[:, 1], np.finfo(pv.dtype).eps, 1 - np.finfo(pv.dtype).eps)
            explicit = -(yv.to_numpy() * np.log(p) + (1 - yv.to_numpy()) * np.log1p(-p)).mean()
            assert np.isclose(valid_loss, explicit)
            rows.append({'learning_rate': rate, 'stage': stage, 'train_log_loss': train_loss,
                         'validation_log_loss': valid_loss, 'validation_roc_auc': roc_auc_score(yv, pv[:, 1])})
        part = pd.DataFrame(rows).query('learning_rate == @rate')
        # Earliest round wins an exact tie in validation loss.
        best = part.loc[part.validation_log_loss.idxmin()]
        summary.append({'learning_rate': rate, 'best_stage': int(best.stage),
                        'minimum_validation_loss': best.validation_log_loss,
                        'validation_loss_300': part.iloc[-1].validation_log_loss,
                        'train_loss_10': part.iloc[9].train_log_loss,
                        'train_loss_300': part.iloc[-1].train_log_loss})
    table = pd.DataFrame(rows)
    stats = pd.DataFrame(summary)
    table.to_csv(OUT / 'staged_metrics.csv', index=False)
    stats.to_csv(OUT / 'summary.csv', index=False)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    font_manager.fontManager.addfont(str(font))
    plt.rcParams['font.sans-serif'] = [font_manager.FontProperties(fname=str(font)).get_name()]
    plt.rcParams['axes.unicode_minus'] = False
    fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharex=True)
    top_max = max(table.train_log_loss.max(), table.validation_log_loss.max()) * 1.06
    lower_max = table.loc[table.stage >= 30, ['train_log_loss', 'validation_log_loss']].to_numpy().max() * 1.08
    for column, rate in enumerate(RATES):
        part = table[table.learning_rate == rate]
        best = stats.loc[stats.learning_rate == rate].iloc[0]
        for row in range(2):
            ax = axes[row, column]
            ax.plot(part.stage, part.train_log_loss, color='#167d9a', label='训练集')
            ax.plot(part.stage, part.validation_log_loss, color='#d26935', label='验证集')
            ax.scatter(best.best_stage, best.minimum_validation_loss, color='#d26935', s=28, zorder=3)
            ax.axvline(best.best_stage, color='gray', ls=':', alpha=0.7)
            ax.grid(alpha=0.2)
            ax.set_xlim(1, 300)
            ax.set_ylim(0, top_max if row == 0 else lower_max)
            ax.set_title(f'学习率 {rate:g}'+ ('（全景）' if row == 0 else '（纵轴局部放大）'))
            if column == 0:
                ax.set_ylabel('对数损失（越低越好）')
            if row == 1:
                ax.set_xlabel('训练轮数（每轮添加一棵树）')
            ax.legend(fontsize=9)
        axes[1, column].annotate(f'验证最低点：第 {int(best.best_stage)} 轮\n损失 {best.minimum_validation_loss:.4f}',
                                (best.best_stage, best.minimum_validation_loss),
                                xytext=(0.38, 0.7), textcoords='axes fraction', fontsize=10,
                                arrowprops={'arrowstyle': '->', 'color': 'gray'})
    fig.suptitle('梯度提升：学习率、训练轮数与训练／验证损失', fontsize=16)
    fig.text(0.5, 0.015, '固定训练与验证划分；树深为 3；随机种子为 1010。上下同列为同一模型，下排放大低损失区间，部分早期曲线超出下排范围。', ha='center', fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(OUT / 'learning_curves.png', dpi=180)
    fig.savefig(OUT / 'learning_curves.svg')
    plt.close(fig)
    info = {'learning_rates': RATES, 'n_estimators': 300, 'max_depth': 3, 'seed': SEED,
            'subsample': 1.0, 'loss': 'log_loss', 'n_iter_no_change': None,
            'features': features, 'fit_split': 'train', 'evaluation_split': 'validation',
            'tie_rule': 'earliest round with minimum validation log loss',
            'python': sys.version, 'executable': sys.executable,
            'versions': {m.__name__: m.__version__ for m in (np, pd, sklearn, matplotlib)},
            'sha256': {s: hashlib.sha256((BASE / f'data/student/{s}.csv').read_bytes()).hexdigest()
                       for s in ('train', 'validation')}}
    (OUT / 'run_info.json').write_text(json.dumps(info, indent=2), encoding='utf-8')
    print(stats.to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
