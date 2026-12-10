"""Full views of linear boundaries, margin references, and all training records."""
from pathlib import Path
import os
import sys
BASE = Path(__file__).resolve().parents[1]
OUT = BASE / '.tmp/svm/report'
os.environ.setdefault('MPLCONFIGDIR', str(OUT / 'matplotlib'))
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE / 'scripts'))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab_utils import load_development, make_model, FEATURES

train, _ = load_development()
for C in [.01, 1, 100]:
    model = make_model('linear', C).fit(train[FEATURES], train.abnormal)
    scaler = model.named_steps['standardscaler']
    svc = model.named_steps['svc']
    w, b = svc.coef_[0], svc.intercept_[0]
    center = scaler.transform(train[FEATURES]).mean(axis=0)
    # Include projections of the data center onto each reference line.
    anchors = np.array([center + (level - (center @ w + b)) * w / (w @ w)
                        for level in [-1, 0, 1]])
    all_points = np.vstack([train[FEATURES].to_numpy(), scaler.inverse_transform(anchors)])
    low, high = all_points.min(axis=0), all_points.max(axis=0)
    pad = .12 * np.maximum(high - low, 1)
    low -= pad
    high += pad
    xx, yy = np.meshgrid(np.linspace(low[0], high[0], 350),
                         np.linspace(low[1], high[1], 350))
    scores = model.decision_function(pd.DataFrame(np.c_[xx.ravel(), yy.ravel()], columns=FEATURES)).reshape(xx.shape)
    fig, ax = plt.subplots(figsize=(9, 6.5), layout='constrained')
    ax.contourf(xx, yy, scores >= 0, levels=[-.5,.5,1.5], colors=['#d7ece9','#fae5d5'], alpha=.85)
    lines = ax.contour(xx, yy, scores, levels=[-1,0,1], colors=['#52686a','#193638','#52686a'], linestyles=['--','-','--'])
    ax.clabel(lines, fmt={-1:'f = -1', 0:'f = 0', 1:'f = +1'}, fontsize=10)
    for cls, color, marker in [(0,'#087c77','o'),(1,'#b75d24','^')]:
        rows = train[train.abnormal == cls]
        ax.scatter(rows[FEATURES[0]], rows[FEATURES[1]], color=color, marker=marker,
                   s=25, alpha=.8, label=['NO: normal','AB: abnormal'][cls])
    sv = train.iloc[svc.support_]
    ax.scatter(sv[FEATURES[0]], sv[FEATURES[1]], s=60, facecolors='none', edgecolors='#193638', linewidths=.6, label='Support vectors')
    ax.set(xlim=(low[0],high[0]), ylim=(low[1],high[1]), xlabel='Pelvic incidence (source scale)',
           ylabel='Degree of spondylolisthesis (source scale)',
           title=f'Linear SVM, C={C:g}: all 186 records and all three reference lines')
    ax.legend(loc='best',fontsize=9)
    ax.grid(alpha=.15)
    fig.savefig(OUT / f'd-linear-C-{C:g}-full.png',dpi=170)
    plt.close(fig)
    print(f'C={C:g}: x range {low[0]:.2f} to {high[0]:.2f}, y range {low[1]:.2f} to {high[1]:.2f}')
