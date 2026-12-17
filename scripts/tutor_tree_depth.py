"""Worksheet A.3 only: run from any directory; never reads test labels."""
from pathlib import Path
import hashlib
import json
import platform
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, roc_auc_score
from sklearn.tree import DecisionTreeClassifier

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results' / 'wdbc' / 'A3_tree_depth'
SEED = 1010


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    paths = {s: BASE / 'data' / 'student' / f'{s}.csv' for s in ('train', 'validation')}
    data = {s: pd.read_csv(p) for s, p in paths.items()}
    features = [c for c in data['train'].columns if c not in ('sample_id', 'malignant')]
    assert len(features) == 30
    audit = {}
    for name, frame in data.items():
        assert frame['sample_id'].is_unique
        assert frame.isna().sum().sum() == 0
        assert set(frame['malignant'].unique()) == {0, 1}
        assert np.isfinite(frame[features].to_numpy()).all()
        audit[name] = {'rows': len(frame), 'label_counts': frame['malignant'].value_counts().sort_index().to_dict(),
                       'missing_cells': int(frame.isna().sum().sum()),
                       'duplicate_feature_rows': int(frame.duplicated(features).sum()),
                       'sha256': hashlib.sha256(paths[name].read_bytes()).hexdigest()}
    overlap = set(data['train']['sample_id']) & set(data['validation']['sample_id'])
    assert not overlap
    audit['train_validation_id_overlap'] = len(overlap)
    audit['feature_ranges'] = data['train'][features].agg(['min', 'max']).to_dict()
    rows = []
    structures = []
    for depth in (1, 2, 3, 4, None):
        model = DecisionTreeClassifier(criterion='gini', max_depth=depth, random_state=SEED)
        model.fit(data['train'][features], data['train']['malignant'])
        structures.append({'max_depth': depth, 'actual_depth': int(model.get_depth()), 'leaves': int(model.get_n_leaves()),
                           'root_feature': features[model.tree_.feature[0]], 'root_threshold': float(model.tree_.threshold[0])})
        for name, frame in data.items():
            y = frame['malignant']
            pred = model.predict(frame[features])
            prob = model.predict_proba(frame[features])[:, list(model.classes_).index(1)]
            tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
            acc = accuracy_score(y, pred)
            ba = balanced_accuracy_score(y, pred)
            assert np.isclose(acc, (tn + tp) / len(y))
            assert np.isclose(ba, (tp / (tp + fn) + tn / (tn + fp)) / 2)
            rows.append({'max_depth': str(depth) if depth else 'unlimited', 'split': name,
                         'actual_depth': model.get_depth(), 'leaves': model.get_n_leaves(),
                         'accuracy': acc, 'balanced_accuracy': ba, 'roc_auc': roc_auc_score(y, prob),
                         'tn': int(tn), 'fp': int(fp), 'fn': int(fn), 'tp': int(tp)})
    table = pd.DataFrame(rows)
    table.to_csv(OUT / 'metrics.csv', index=False, encoding='utf-8-sig')
    versions = {m.__name__: m.__version__ for m in (np, pd, sklearn, matplotlib)}
    info = {'python': platform.python_version(), 'executable': sys.executable, 'versions': versions,
            'features': features, 'label': 'malignant', 'seed': SEED, 'criterion': 'gini',
            'depth_grid': [1, 2, 3, 4, None], 'preprocessing': 'none',
            'fixed_parameters': {'splitter': 'best', 'min_samples_split': 2, 'min_samples_leaf': 1,
                                 'max_features': None, 'class_weight': None, 'ccp_alpha': 0.0},
            'audit': audit, 'trees': structures, 'test_accessed': False}
    (OUT / 'run_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    available = {f.name for f in font_manager.fontManager.ttflist}
    for font in ('Microsoft YaHei', 'SimHei', 'SimSun'):
        if font in available:
            plt.rcParams['font.sans-serif'] = [font]
            break
    plt.rcParams['axes.unicode_minus'] = False
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for ax, metric, title in zip(axes, ('accuracy', 'balanced_accuracy'), ('准确率', '平衡准确率')):
        for split, label, color, marker in (('train', '训练集（341 条）', '#167d9a', 'o'),
                                             ('validation', '验证集（114 条）', '#d26935', 's')):
            values = table.loc[table['split'] == split, metric].to_numpy()
            ax.plot(range(5), values, label=label, color=color, marker=marker, linewidth=2)
            for i, value in enumerate(values):
                ax.annotate(f'{value:.3f}', (i, value), xytext=(0, 9 if split == 'train' else -17),
                            textcoords='offset points', ha='center', fontsize=9, color=color)
        ax.set_xticks(range(5), ['1', '2', '3', '4', '不限\n（实际深度 7）' if structures[-1]['actual_depth'] == 7
                                                else f'不限\n（实际深度 {structures[-1]["actual_depth"]}）'])
        ax.set_xlabel('最大深度（按实验设置等距排列）')
        ax.set_title(title)
        ax.set_ylim(0.82, 1.035)
        ax.grid(alpha=0.2)
        ax.legend(loc='lower right', fontsize=9)
    axes[0].set_ylabel('分数（越高越好）')
    fig.suptitle('WDBC：决策树深度与训练 / 验证表现', fontsize=15)
    fig.text(0.5, 0.015, '固定划分、Gini 准则、随机种子 1010；30 个特征；未使用测试标签。纵轴从 0.82 起。',
             ha='center', fontsize=9)
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    fig.savefig(OUT / 'depth_comparison.png', dpi=180)
    fig.savefig(OUT / 'depth_comparison.svg')
    plt.close(fig)
    print(table.to_string(index=False))
    print('Output:', OUT)


if __name__ == '__main__':
    main()
