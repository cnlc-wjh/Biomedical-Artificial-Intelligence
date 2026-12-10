"""Worksheet E first comparison: fixed C=1, gamma only; no test access."""
from pathlib import Path
import os
import sys
BASE = Path(__file__).resolve().parents[1]
OUT = BASE / '.tmp/svm/report'
OUT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR', str(OUT / 'matplotlib'))
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE / 'scripts'))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
from sklearn.metrics.pairwise import rbf_kernel, pairwise_kernels
from lab_utils import load_development, make_model, assess, FEATURES

train, validation = load_development()
similarities = []
for distance in [1., 2.]:
    for gamma in [.1, 1.]:
        value = float(np.exp(-gamma * distance**2))
        assert np.isclose(value, rbf_kernel([[0., 0.]], [[distance, 0.]], gamma=gamma)[0, 0])
        similarities.append(dict(distance=distance, gamma=gamma, similarity=value))
pd.DataFrame(similarities).to_csv(OUT/'e-rbf-similarity.csv', index=False)

fig, axes = plt.subplots(2, 3, figsize=(16, 10))
full = (10, 145, -45, 455)
detail = (18, 104, -25, 135)
outside = int(((train[FEATURES[0]] < detail[0]) | (train[FEATURES[0]] > detail[1]) |
               (train[FEATURES[1]] < detail[2]) | (train[FEATURES[1]] > detail[3])).sum())
results = []
for col, (kernel, gamma) in enumerate([('linear', .1), ('poly', .1), ('rbf', .1)]):
    model = make_model(kernel, C=1, gamma=gamma).fit(train[FEATURES], train.abnormal)
    svc = model.named_steps['svc']
    assert svc.fit_status_ == 0
    results.append(assess(model, train, validation, kernel=kernel, C=1, gamma=gamma))
    # Check the support-vector expansion against the pipeline's score.
    z = model.named_steps['standardscaler'].transform(validation[FEATURES])
    expanded = pairwise_kernels(z, svc.support_vectors_, metric=kernel, filter_params=True, gamma=gamma, degree=2, coef0=1.) @ svc.dual_coef_[0] + svc.intercept_[0]
    np.testing.assert_allclose(expanded, model.decision_function(validation[FEATURES]), atol=1e-8, rtol=0)
    for row, bounds in enumerate([full, detail]):
        ax = axes[row, col]
        x0,x1,y0,y1 = bounds
        xx,yy = np.meshgrid(np.linspace(x0,x1,450),np.linspace(y0,y1,450))
        score = model.decision_function(pd.DataFrame(np.c_[xx.ravel(),yy.ravel()],columns=FEATURES)).reshape(xx.shape)
        ax.contourf(xx,yy,score>=0,levels=[-.5,.5,1.5],colors=['#d7ece9','#fae5d5'])
        levels = [v for v in [-1,0,1] if score.min() < v < score.max()]
        if levels:
            ax.contour(xx,yy,score,levels=levels,colors=['#193638' if v==0 else '#52686a' for v in levels],linestyles=['-' if v==0 else '--' for v in levels],linewidths=[1.6 if v==0 else 1 for v in levels])
        for cls,color,marker in [(0,'#087c77','o'),(1,'#b75d24','^')]:
            points=train[train.abnormal==cls]
            ax.scatter(points[FEATURES[0]],points[FEATURES[1]],c=color,marker=marker,s=19,alpha=.8)
        sv=train.iloc[svc.support_]
        ax.scatter(sv[FEATURES[0]],sv[FEATURES[1]],s=46,facecolors='none',edgecolors='#193638',linewidths=.65)
        ax.set(xlim=(x0,x1),ylim=(y0,y1),xlabel='Pelvic incidence (source scale)',
               title=f'({chr(97+row*3+col)}) {kernel}, C=1 | '+('Full data extent' if row==0 else f'Detail: {186-outside} visible'))
        if col == 0: ax.set_ylabel('Degree of spondylolisthesis (source scale)')
        ax.grid(alpha=.15)
        if row == 0:
            ax.add_patch(Rectangle((detail[0],detail[2]),detail[1]-detail[0],detail[3]-detail[2],fill=False,edgecolor='#7151a3',linewidth=1.5,linestyle=':'))
        ax.text(.02,.02,'186 training records' if row==0 else f'{outside} records outside; all retained',transform=ax.transAxes,fontsize=9,bbox=dict(facecolor='white',alpha=.8,edgecolor='none'))
handles=[Line2D([],[],color='#087c77',marker='o',linestyle='none',label='NO: normal'),
         Line2D([],[],color='#b75d24',marker='^',linestyle='none',label='AB: abnormal'),
         Line2D([],[],color='#193638',marker='o',markerfacecolor='none',linestyle='none',label='Support vector'),
         Line2D([],[],color='#193638',label='Boundary: f=0'),
         Line2D([],[],color='#52686a',linestyle='--',label='Score contours: f=+/-1'),
         Patch(facecolor='#d7ece9',label='Predicted NO'),Patch(facecolor='#fae5d5',label='Predicted AB')]
fig.legend(handles=handles,loc='lower center',ncol=4,frameon=False,bbox_to_anchor=(.5,.005),fontsize=10)
fig.suptitle('Linear, quadratic polynomial, and RBF | C=1 | overview above, corresponding detail below',fontsize=17,y=.985)
fig.subplots_adjust(left=.065,right=.985,top=.93,bottom=.13,hspace=.30,wspace=.22)
fig.savefig(OUT/'e-kernels-six-panels.png',dpi=190)
fig.savefig(OUT/'e-kernels-six-panels.pdf')
plt.close(fig)
table=pd.DataFrame(results)
table.to_csv(OUT/'e-kernels.csv',index=False)
print(pd.DataFrame(similarities).to_string(index=False))
print(table[['kernel','gamma','C','train_errors','n_sv','train_balanced_accuracy','val_balanced_accuracy']].to_string(index=False))

