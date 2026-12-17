"""Worksheet C.2: 1,000 bootstrap draws from five indices."""
from pathlib import Path
import json
import platform
import sys
from itertools import product
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import PercentFormatter

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / 'results' / 'C2_bootstrap_simulation'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    n, repetitions, seed = 5, 1000, 1010
    draws = np.random.default_rng(seed).integers(1, n + 1, size=(repetitions, n))
    counts = np.array([len(set(row)) for row in draws])
    included = counts / n
    oob = 1 - included
    theory_oob = (1 - 1 / n) ** n
    # Independent exact check across all 5**5 equally likely draw sequences.
    exact_counts = np.array([len(set(row)) for row in product(range(n), repeat=n)])
    assert np.isclose(exact_counts.mean() / n, 1 - theory_oob)
    assert np.allclose(included + oob, 1)
    table = pd.DataFrame(draws, columns=[f'draw_{i+1}' for i in range(n)])
    table.insert(0, 'repetition', np.arange(1, repetitions + 1))
    table['unique_count'] = counts
    table['included_fraction'] = included
    table['oob_fraction'] = oob
    table.to_csv(OUT / 'simulation.csv', index=False)
    frequencies = np.bincount(counts, minlength=n + 1)[1:]
    pd.DataFrame({'unique_count': range(1, n + 1), 'frequency': frequencies}).to_csv(OUT / 'frequencies.csv', index=False)
    summary = {'n': n, 'repetitions': repetitions, 'seed': seed,
               'theoretical_included': 1 - theory_oob, 'theoretical_oob': theory_oob,
               'observed_included': float(included.mean()), 'observed_oob': float(oob.mean()),
               'python': platform.python_version(), 'executable': sys.executable,
               'versions': {m.__name__: m.__version__ for m in (np, pd, matplotlib)},
               'input': 'synthetic indices [1,2,3,4,5]', 'exact_enumeration_sequences': len(exact_counts)}
    (OUT / 'run_info.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    plt.rcParams['font.sans-serif'] = [next((f for f in ('Microsoft YaHei', 'SimHei', 'SimSun') if f in fonts), 'DejaVu Sans')]
    plt.rcParams['axes.unicode_minus'] = False
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    axes[0].bar(np.arange(1, n + 1) / n, frequencies, width=0.13, color='#167d9a')
    for k, frequency in enumerate(frequencies, 1):
        axes[0].text(k / n, frequency + 7, str(frequency), ha='center')
    axes[0].set_xticks(np.arange(1, n + 1) / n)
    axes[0].xaxis.set_major_formatter(PercentFormatter(1))
    axes[0].set_ylim(0, frequencies.max() * 1.16)
    axes[0].set_xlabel('一轮中至少出现一次的不同索引占比')
    axes[0].set_ylabel('出现轮数（共 1,000 轮）')
    axes[0].set_title('每轮的抽样结果会变化')
    steps = np.arange(1, repetitions + 1)
    for values, theoretical, label, color in ((included, 1-theory_oob, '不同索引占比', '#167d9a'), (oob, theory_oob, '袋外占比', '#d26935')):
        axes[1].plot(steps, np.cumsum(values) / steps, label=f'{label}累计均值', color=color)
        axes[1].axhline(theoretical, linestyle='--', color=color, label=f'理论值 {theoretical:.3%}')
    axes[1].set_ylim(0, 1)
    axes[1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1].set_xlabel('已模拟轮数')
    axes[1].set_ylabel('截至该轮的平均占比')
    axes[1].set_title('累计平均值与理论期望对照')
    axes[1].legend(fontsize=9, loc='center right')
    axes[1].grid(alpha=0.2)
    fig.suptitle('自助抽样模拟，每轮从五个索引中有放回抽五次', fontsize=15)
    fig.text(0.5, 0.015, '随机种子 1010；占比分母均为原始索引数 5；不同索引占比 + 袋外占比 = 100%。', ha='center', fontsize=10)
    fig.tight_layout(rect=(0, 0.05, 1, 0.94))
    fig.savefig(OUT / 'simulation.png', dpi=180)
    fig.savefig(OUT / 'simulation.svg')
    plt.close(fig)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print('Frequencies:', frequencies.tolist())


if __name__ == '__main__':
    main()
