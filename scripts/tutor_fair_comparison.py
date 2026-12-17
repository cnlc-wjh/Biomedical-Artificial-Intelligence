"""Worksheet F: four fixed course models, shared validation and CV splits."""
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
from sklearn.base import clone
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedKFold
from demo_ensemble import load, models, score, SEED

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results/wdbc/F_fair_comparison'
NAMES = ('logistic', 'rbf_svm', 'random_forest', 'gradient_boosting')
LABELS = ('逻辑回归', '径向基核支持向量机', '随机森林', '梯度提升')


def evaluate(model, frame, features, label):
    y = frame[label]
    pred = model.predict(frame[features])
    scores = score(model, frame[features])
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    ba = balanced_accuracy_score(y, pred)
    assert np.isclose(ba, (tp / (tp + fn) + tn / (tn + fp)) / 2)
    # Pairwise ranking independently verifies AUC, counting ties as half a success.
    positive = scores[y.to_numpy() == 1]
    negative = scores[y.to_numpy() == 0]
    auc = roc_auc_score(y, scores)
    assert np.isclose(auc, ((positive[:, None] > negative).mean() +
                            0.5 * (positive[:, None] == negative).mean()))
    return {'roc_auc': float(auc), 'balanced_accuracy': float(ba),
            'tn': int(tn), 'fp': int(fp), 'fn': int(fn), 'tp': int(tp)}, scores, pred


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, valid, features, label, _ = load('wdbc')
    assert train.sample_id.is_unique and valid.sample_id.is_unique
    assert not set(train.sample_id) & set(valid.sample_id)
    assert not train.isna().any().any() and not valid.isna().any().any()
    dev = pd.concat([train, valid], ignore_index=True)
    folds = list(StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED).split(dev[features], dev[label]))
    assignment = np.zeros(len(dev), dtype=int)
    for fold, (_, held_out) in enumerate(folds, 1):
        assignment[held_out] = fold
    pd.DataFrame({'sample_id': dev.sample_id, 'held_out_fold': assignment}).to_csv(OUT / 'fold_assignment.csv', index=False)
    templates = models()
    validation_rows, fold_rows, prediction_rows = [], [], []
    for name in NAMES:
        fitted = clone(templates[name]).fit(train[features], train[label])
        metrics, scores, predictions = evaluate(fitted, valid, features, label)
        validation_rows.append({'model': name, **metrics})
        prediction_rows.extend({'model': name, 'evaluation': 'validation', 'fold': 0,
                                'sample_id': sid, 'label': int(y), 'score': float(s), 'prediction': int(p)}
                               for sid, y, s, p in zip(valid.sample_id, valid[label], scores, predictions))
        for fold, (fit_idx, held_out) in enumerate(folds, 1):
            fit, evaluation = dev.iloc[fit_idx], dev.iloc[held_out]
            model = clone(templates[name]).fit(fit[features], fit[label])
            if name in ('logistic', 'rbf_svm'):
                assert np.allclose(model.steps[0][1].mean_, fit[features].mean().to_numpy())
            metrics, scores, predictions = evaluate(model, evaluation, features, label)
            fold_rows.append({'model': name, 'fold': fold, **metrics})
            prediction_rows.extend({'model': name, 'evaluation': 'cv', 'fold': fold,
                                    'sample_id': sid, 'label': int(y), 'score': float(s), 'prediction': int(p)}
                                   for sid, y, s, p in zip(evaluation.sample_id, evaluation[label], scores, predictions))
        print('Finished', name, flush=True)
    validation = pd.DataFrame(validation_rows)
    cv = pd.DataFrame(fold_rows)
    summary = cv.groupby('model', sort=False).agg(cv_auc_mean=('roc_auc', 'mean'), cv_auc_sd=('roc_auc', 'std'),
                                               cv_ba_mean=('balanced_accuracy', 'mean'), cv_ba_sd=('balanced_accuracy', 'std')).reset_index()
    summary = validation.merge(summary, on='model')
    summary.to_csv(OUT / 'model_comparison.csv', index=False)
    cv.to_csv(OUT / 'cv_fold_metrics.csv', index=False)
    pd.DataFrame(prediction_rows).to_csv(OUT / 'predictions.csv', index=False)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    font_manager.fontManager.addfont(str(font))
    plt.rcParams['font.sans-serif'] = [font_manager.FontProperties(fname=str(font)).get_name()]
    plt.rcParams['axes.unicode_minus'] = False
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.8))
    x = np.arange(4)
    for offset, column, title, color in ((-0.18, 'roc_auc', '受试者工作特征曲线下面积', '#167d9a'),
                                         (0.18, 'balanced_accuracy', '平衡准确率', '#d26935')):
        axes[0].bar(x + offset, summary[column], width=0.36, label=title, color=color)
        for i, value in enumerate(summary[column]):
            axes[0].text(i + offset, value + 0.009, f'{value:.3f}', ha='center', fontsize=9)
    axes[0].set_ylim(0, 1.10)
    axes[0].set_title('原训练集拟合后的固定验证集表现')
    axes[0].set_ylabel('分数（越高越好）')
    axes[0].legend(loc='lower center', fontsize=9)
    for i, name in enumerate(NAMES):
        values = cv.loc[cv.model == name, 'roc_auc'].to_numpy()
        axes[1].scatter(i + np.linspace(-0.10, 0.10, 5), values, color='#73828c', s=22, zorder=3,
                        label='各折分数' if i == 0 else None)
    axes[1].errorbar(x, summary.cv_auc_mean, yerr=summary.cv_auc_sd, fmt='o', color='#167d9a',
                     capsize=5, label='均值及折间标准差')
    for i, row in summary.iterrows():
        axes[1].text(i, 1.018, f'{row.cv_auc_mean:.4f}\n±{row.cv_auc_sd:.4f}', ha='center', fontsize=10)
    axes[1].set_ylim(0.90, 1.045)
    axes[1].set_title('开发集五折交叉验证的排序表现')
    axes[1].set_ylabel('受试者工作特征曲线下面积（局部纵轴）')
    axes[1].legend(loc='lower center', fontsize=9)
    for ax in axes:
        ax.set_xticks(x, LABELS, rotation=12, ha='right')
        ax.grid(axis='y', alpha=0.2)
        ax.set_axisbelow(True)
    fig.suptitle('公平比较：四种固定参数模型', fontsize=16)
    fig.text(0.5, 0.015, '固定验证集为 114 条；开发集为 455 条。各模型共用同一五折划分；逻辑回归与支持向量机在折内标准化。误差条为折间标准差。', ha='center', fontsize=10)
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    fig.savefig(OUT / 'fair_comparison.png', dpi=180)
    fig.savefig(OUT / 'fair_comparison.svg')
    plt.close(fig)
    info = {'seed': SEED, 'cv': '5-fold stratified shuffled, shared splits', 'sd_ddof': 1,
            'n_train': len(train), 'n_validation': len(valid), 'n_development': len(dev), 'features': features,
            'parameters': {n: templates[n].get_params() for n in NAMES}, 'selection': 'fixed course parameters',
            'history': 'validation used in preceding teaching activities; development CV is internal evaluation',
            'python': sys.version, 'executable': sys.executable,
            'versions': {m.__name__: m.__version__ for m in (np, pd, sklearn, matplotlib)},
            'sha256': {s: hashlib.sha256((BASE / f'data/student/{s}.csv').read_bytes()).hexdigest()
                       for s in ('train', 'validation')}}
    (OUT / 'run_info.json').write_text(json.dumps(info, indent=2, default=str), encoding='utf-8')
    print(summary.to_string(index=False), flush=True)


if __name__ == '__main__':
    main()
