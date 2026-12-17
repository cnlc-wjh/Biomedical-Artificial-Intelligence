"""Worksheet D.3, course forest and validation permutation importance."""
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
from demo_ensemble import load, feature_importance, SEED

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results/wdbc/D_feature_importance'


def main():
    font_path = Path('C:/Windows/Fonts/msyh.ttc')
    if font_path.exists():
        font_manager.fontManager.addfont(str(font_path))
        plt.rcParams['font.sans-serif'] = [font_manager.FontProperties(fname=str(font_path)).get_name()]
    plt.rcParams['axes.unicode_minus'] = False
    OUT.mkdir(parents=True, exist_ok=True)
    train, valid, features, label, _ = load('wdbc')
    table = feature_importance(train[features], train[label], valid[features], valid[label])
    assert np.isclose(table.impurity_importance.sum(), 1)
    table.to_csv(OUT / 'feature_importance.csv', index=False)
    corr = train[features].corr()
    pairs = [{'feature_1': a, 'feature_2': b, 'correlation': float(corr.loc[a, b])}
             for i, a in enumerate(features) for b in features[i + 1:]]
    pd.DataFrame(pairs).to_csv(OUT / 'feature_correlations.csv', index=False)
    gini = table.nlargest(8, 'impurity_importance').iloc[::-1]
    perm = table.nlargest(8, 'permutation_auc_drop_mean').iloc[::-1]
    selected = ['worst perimeter', 'worst area', 'worst radius']
    chinese = {
        'worst perimeter': '最差周长', 'worst area': '最差面积', 'worst radius': '最差半径',
        'worst concave points': '最差凹点数', 'mean concave points': '平均凹点数',
        'mean area': '平均面积', 'mean perimeter': '平均周长', 'mean radius': '平均半径',
        'worst texture': '最差纹理', 'worst smoothness': '最差平滑度',
        'mean concavity': '平均凹度', 'mean smoothness': '平均平滑度', 'mean texture': '平均纹理',
    }
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.8), gridspec_kw={'width_ratios': [1.2, 1.2, 1]})
    axes[0].barh(gini.feature.map(chinese), gini.impurity_importance, color='#167d9a')
    axes[0].set_title('不纯度重要性前八名')
    axes[0].set_xlabel('归一化的加权基尼不纯度下降量')
    axes[1].barh(perm.feature.map(chinese), perm.permutation_auc_drop_mean,
                 xerr=perm.permutation_auc_drop_sd, color='#d26935', capsize=3)
    axes[1].set_title('验证集置换重要性前八名')
    axes[1].set_xlabel('受试者工作特征曲线下面积下降量\n（打乱二十次的均值及标准差）')
    axes[1].axvline(0, color='gray', lw=1)
    matrix = corr.loc[selected, selected].to_numpy()
    heat = axes[2].imshow(matrix, vmin=-1, vmax=1, cmap='RdBu_r')
    names = [chinese[feature] for feature in selected]
    axes[2].set_xticks(range(3), names, rotation=35, ha='right')
    axes[2].set_yticks(range(3), names)
    axes[2].set_title('训练集特征的皮尔逊相关系数')
    for i in range(3):
        for j in range(3):
            axes[2].text(j, i, f'{matrix[i,j]:.3f}', ha='center', va='center', color='white')
    fig.colorbar(heat, ax=axes[2], fraction=0.046, pad=0.04)
    for ax in axes[:2]:
        ax.grid(axis='x', alpha=0.2)
        ax.set_axisbelow(True)
    fig.suptitle('乳腺肿块数据随机森林：两种特征重要性对照', fontsize=15)
    fig.text(0.5, 0.015, '三百棵树；每节点按特征数平方根抽取候选特征；随机种子为 1010。训练集拟合，固定验证集置换。误差条表示随机打乱的波动。', ha='center', fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    fig.savefig(OUT / 'importance_comparison.png', dpi=180)
    fig.savefig(OUT / 'importance_comparison.svg')
    plt.close(fig)
    info = {'seed': SEED, 'n_estimators': 300, 'max_features': 'sqrt', 'n_repeats': 20,
            'scoring': 'roc_auc', 'correlation_data': 'train', 'permutation_data': 'validation',
            'features': features, 'n_train': len(train), 'n_validation': len(valid),
            'python': sys.version, 'executable': sys.executable,
            'versions': {m.__name__: m.__version__ for m in (np, pd, sklearn, matplotlib)},
            'input_sha256': {s: hashlib.sha256((BASE / f'data/student/{s}.csv').read_bytes()).hexdigest()
                             for s in ('train', 'validation')}}
    (OUT / 'run_info.json').write_text(json.dumps(info, indent=2), encoding='utf-8')
    print(table.nlargest(8, 'impurity_importance').to_string(index=False))
    print('Permutation ranking:', perm.feature.iloc[::-1].tolist())
    print(table.set_index('feature').loc[selected].to_string())
    print(corr.loc[selected, selected].to_string())


if __name__ == '__main__':
    main()
