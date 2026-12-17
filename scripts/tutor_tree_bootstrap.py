"""Worksheet A.4: five prespecified bootstrap refits, no test access."""
from pathlib import Path
import hashlib
import json
import sys
import platform
import numpy as np
import pandas as pd
import sklearn
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from sklearn.tree import DecisionTreeClassifier, plot_tree

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results' / 'wdbc' / 'A4_bootstrap_trees'
SEED = 1010


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path = BASE / 'data/student/train.csv'
    train = pd.read_csv(path)
    features = [c for c in train if c not in ('sample_id', 'malignant')]
    assert len(features) == 30 and train.sample_id.is_unique
    assert not train.isna().any().any()
    assert np.isfinite(train[features].to_numpy()).all()
    X, y = train[features], train.malignant
    baseline = DecisionTreeClassifier(max_depth=2, criterion='gini', random_state=SEED).fit(X, y)
    rng = np.random.default_rng(SEED)
    trees = [baseline]
    rows, draws = [], []
    for i in range(5):
        idx = rng.choice(len(train), size=len(train), replace=True)
        model = DecisionTreeClassifier(max_depth=2, criterion='gini', random_state=SEED).fit(X.iloc[idx], y.iloc[idx])
        trees.append(model)
        rows.append({'resample': i + 1, 'draws': len(idx), 'unique_records': len(np.unique(idx)),
                     'root_feature': features[model.tree_.feature[0]], 'root_threshold': float(model.tree_.threshold[0]),
                     'malignant_draws': int(y.iloc[idx].sum())})
        draws.extend({'resample': i + 1, 'draw_number': j + 1, 'original_row_zero_based': int(k),
                      'sample_id': train.iloc[k].sample_id} for j, k in enumerate(idx))
    table = pd.DataFrame(rows)
    table.to_csv(OUT / 'root_comparison.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(draws).to_csv(OUT / 'bootstrap_draws.csv', index=False, encoding='utf-8-sig')
    info = {'python': platform.python_version(), 'executable': sys.executable,
            'versions': {m.__name__: m.__version__ for m in (np, pd, sklearn, matplotlib)},
            'input_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'features': features,
            'bootstrap_seed': SEED, 'model_seed': SEED, 'n_refits': 5, 'max_depth': 2,
            'criterion': 'gini', 'sampling': '341 iid row draws with replacement per refit',
            'preprocessing': 'none', 'test_accessed': False,
            'baseline_root': {'feature': features[baseline.tree_.feature[0]],
                              'threshold': float(baseline.tree_.threshold[0])}}
    (OUT / 'run_info.json').write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding='utf-8')
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams['font.sans-serif'] = [next((f for f in ('Microsoft YaHei', 'SimHei', 'SimSun') if f in fonts), 'DejaVu Sans')]
    plt.rcParams['axes.unicode_minus'] = False
    fig, axes = plt.subplots(2, 3, figsize=(20, 10))
    for i, (ax, model) in enumerate(zip(axes.flat, trees)):
        plot_tree(model, ax=ax, feature_names=features, class_names=['良性', '恶性'],
                  impurity=False, filled=True, rounded=True, precision=4, fontsize=9)
        title = '原训练集（未重抽样）' if i == 0 else f'Bootstrap {i}：341 次抽取，{rows[i-1]["unique_records"]} 条不同记录'
        ax.set_title(title, fontsize=13, pad=12)
    fig.suptitle('训练样本组成变化：原始浅树与 5 棵 Bootstrap 浅树', fontsize=20)
    fig.text(0.5, 0.02, '每棵树 max_depth=2、Gini、模型随机种子 1010；value=[良性计数, 恶性计数]；重抽样计数包含重复记录。\n每个节点：条件成立走左侧（≤），不成立走右侧（>）。颜色表示预测类别，深浅反映纯度；各子图位置不表示坐标。',
             ha='center', fontsize=12)
    fig.tight_layout(rect=(0, 0.08, 1, 0.94))
    fig.savefig(OUT / 'bootstrap_trees.png', dpi=180)
    fig.savefig(OUT / 'bootstrap_trees.svg')
    plt.close(fig)
    print('Baseline:', info['baseline_root'])
    print(table.to_string(index=False))


if __name__ == '__main__':
    main()
