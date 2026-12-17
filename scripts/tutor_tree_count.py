"""Reproduce worksheet D.2 using the course model definitions."""
from pathlib import Path
import hashlib
import json
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
import sklearn
from demo_ensemble import load, tree_count_curve, SEED

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results/wdbc/D_tree_count'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    train, valid, features, label, _ = load('wdbc')
    table = tree_count_curve(train[features], train[label], valid[features], valid[label])
    table.to_csv(OUT / 'tree_count_curve.csv', index=False)
    font = font_manager.FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
    font_manager.fontManager.addfont(font.get_file())
    plt.rcParams['font.sans-serif'] = [font.get_name()]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for name, text, color in [('bagging', '全特征装袋集成', '#167d9a'), ('random_forest', '随机森林', '#d26935')]:
        part = table[table.model == name]
        for ax, metric in zip(axes, ['validation_roc_auc', 'oob_accuracy']):
            ax.plot(part.n_trees, part[metric], 'o-', label=text, color=color)
            ax.set_xlabel('树的数量')
            ax.grid(alpha=.2)
            ax.legend()
    axes[0].set_title('验证集受试者工作特征曲线下面积')
    axes[1].set_title('袋外准确率（五十棵树起记录）')
    fig.tight_layout()
    fig.savefig(OUT / 'tree_count_curve.png', dpi=200)
    fig.savefig(OUT / 'tree_count_curve.svg')
    plt.close(fig)
    info = {'seed': SEED, 'tree_counts': [1, 10, 50, 100, 300],
            'python': sys.version, 'sklearn': sklearn.__version__,
            'input_sha256': {s: hashlib.sha256((BASE / f'data/student/{s}.csv').read_bytes()).hexdigest()
                             for s in ['train', 'validation']}}
    (OUT / 'run_info.json').write_text(json.dumps(info, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
