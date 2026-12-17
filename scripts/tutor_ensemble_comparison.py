"""Worksheet D opening comparison only, reusing course models and data loader."""
from pathlib import Path
import hashlib
import json
import platform
import sys

import numpy as np
import pandas as pd
import sklearn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from sklearn.base import clone
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, roc_auc_score
from demo_ensemble import load, models, SEED

OUT = Path(__file__).resolve().parents[1] / 'results/wdbc/D_model_comparison'
NAMES = ('single_tree', 'bagging', 'random_forest')
LABELS = ('单树\n深度 4', 'Bagging\n100 棵全特征树', '随机森林\n100 棵 sqrt 特征树')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, valid, features, label, _ = load('wdbc')
    assert train.sample_id.is_unique and valid.sample_id.is_unique
    assert not set(train.sample_id) & set(valid.sample_id)
    assert not train.isna().any().any() and not valid.isna().any().any()
    X, y, Xv, yv = train[features], train[label], valid[features], valid[label]
    assert np.isfinite(X.to_numpy()).all() and np.isfinite(Xv.to_numpy()).all()
    rng = np.random.default_rng(SEED)
    indices = np.asarray([rng.choice(len(y), len(y), replace=True) for _ in range(30)])
    np.save(OUT / 'resample_indices.npy', indices)
    rows, per_sample, predictions = [], [], []
    templates = models()
    for name in NAMES:
        model = clone(templates[name]).fit(X, y)
        probability = model.predict_proba(Xv)[:, 1]
        pred = model.predict(Xv)
        tn, fp, fn, tp = confusion_matrix(yv, pred, labels=[0, 1]).ravel()
        ba = balanced_accuracy_score(yv, pred)
        assert np.isclose(ba, (tp / (tp + fn) + tn / (tn + fp)) / 2)
        probabilities, classes = [], []
        for refit, idx in enumerate(indices, 1):
            fitted = clone(templates[name]).fit(X.iloc[idx], y.iloc[idx])
            p = fitted.predict_proba(Xv)[:, 1]
            c = fitted.predict(Xv)
            probabilities.append(p)
            classes.append(c)
            predictions.extend({'model': name, 'refit': refit, 'sample_id': sid,
                                'probability': float(prob), 'prediction': int(category)}
                               for sid, prob, category in zip(valid.sample_id, p, c))
        probabilities, classes = np.asarray(probabilities), np.asarray(classes)
        sd = probabilities.std(axis=0, ddof=0)
        flips = classes.min(axis=0) != classes.max(axis=0)
        assert np.allclose(sd, np.sqrt(((probabilities - probabilities.mean(axis=0)) ** 2).mean(axis=0)))
        rows.append({'model': name, 'roc_auc': roc_auc_score(yv, probability), 'balanced_accuracy': ba,
                     'tn': int(tn), 'fp': int(fp), 'fn': int(fn), 'tp': int(tp),
                     'prediction_sd_mean': float(sd.mean()), 'prediction_sd_max': float(sd.max()),
                     'class_flip_count': int(flips.sum()), 'class_flip_rate': float(flips.mean())})
        per_sample.extend({'model': name, 'sample_id': sid, 'prediction_sd': float(s), 'flipped': bool(f)}
                          for sid, s, f in zip(valid.sample_id, sd, flips))
        print('Finished', name, flush=True)
    table = pd.DataFrame(rows)
    table.to_csv(OUT / 'metrics.csv', index=False)
    pd.DataFrame(predictions).to_csv(OUT / 'refit_predictions.csv', index=False)
    pd.DataFrame(per_sample).to_csv(OUT / 'per_sample_stability.csv', index=False)
    pd.DataFrame({'sample_id': valid.sample_id, 'malignant': yv}).to_csv(OUT / 'validation_labels.csv', index=False)
    info = {'seed': SEED, 'n_refits': 30, 'features': features, 'preprocessing': 'none',
            'n_train': len(train), 'n_validation': len(valid), 'python': platform.python_version(),
            'executable': sys.executable, 'versions': {m.__name__: m.__version__ for m in (np, pd, sklearn, matplotlib)},
            'input_sha256': {s: hashlib.sha256((OUT.parents[2] / f'data/student/{s}.csv').read_bytes()).hexdigest()
                             for s in ('train', 'validation')},
            'model_parameters': {name: templates[name].get_params() for name in NAMES},
            'sd_ddof': 0, 'flip_definition': 'any class disagreement across 30 refits using model.predict',
            'design': 'shared outer bootstrap resamples; fixed model seeds; ensembles retain internal bootstrap',
            'test_accessed': False}
    (OUT / 'run_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams['font.sans-serif'] = [next((f for f in ('Microsoft YaHei', 'SimHei', 'SimSun') if f in fonts), 'DejaVu Sans')]
    plt.rcParams['axes.unicode_minus'] = False
    colors = ['#73828c', '#167d9a', '#d26935']
    fig, axes = plt.subplots(1, 3, figsize=(14, 5.3))
    x = np.arange(3)
    axes[0].bar(x - 0.18, table.roc_auc, width=0.36, color='#167d9a', label='ROC-AUC')
    axes[0].bar(x + 0.18, table.balanced_accuracy, width=0.36, color='#d26935', label='平衡准确率')
    for offset, metric in ((-0.18, 'roc_auc'), (0.18, 'balanced_accuracy')):
        for i, value in enumerate(table[metric]):
            axes[0].text(i + offset, value + 0.012, f'{value:.3f}', ha='center', fontsize=9)
    axes[0].set_ylim(0, 1.15)
    axes[0].set_title('原训练集拟合后的验证表现\n越高越好')
    axes[0].legend(loc='lower center', fontsize=9)
    axes[1].bar(x, table.prediction_sd_mean, color=colors)
    axes[1].set_ylim(0, table.prediction_sd_mean.max() * 1.3)
    axes[1].set_title('30 次重拟合的概率波动\n逐样本 SD 再取平均，越低越稳定')
    for i, value in enumerate(table.prediction_sd_mean):
        axes[1].text(i, value + 0.003, f'{value:.4f}', ha='center')
    axes[2].bar(x, table.class_flip_rate * 100, color=colors)
    axes[2].set_ylim(0, 100)
    axes[2].set_title('30 次重拟合中曾改变预测类别\n的验证样本占比，越低越稳定')
    axes[2].set_ylabel('验证样本占比（%）')
    for i, row in table.iterrows():
        axes[2].text(i, row.class_flip_rate * 100 + 2, f'{row.class_flip_rate:.1%}\n({row.class_flip_count}/114)', ha='center')
    for ax in axes:
        ax.set_xticks(x, LABELS, fontsize=10)
        ax.grid(axis='y', alpha=0.2)
        ax.set_axisbelow(True)
    fig.suptitle('WDBC：单树、Bagging 与随机森林', fontsize=17)
    fig.text(0.5, 0.015, '341 条训练记录，114 条固定验证记录；三种模型共用 30 份外层 bootstrap 训练集；模型随机种子固定为 1010。', ha='center', fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 0.92))
    fig.savefig(OUT / 'comparison.png', dpi=180)
    fig.savefig(OUT / 'comparison.svg')
    plt.close(fig)
    print(table.to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
