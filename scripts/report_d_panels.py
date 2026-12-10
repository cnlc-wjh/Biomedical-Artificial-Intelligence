"""Six-panel overview/detail comparison, replotted from fitted models."""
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
from matplotlib.patches import Rectangle, Patch
from matplotlib.lines import Line2D
from lab_utils import load_development, make_model, FEATURES

train, _ = load_development()
fig, axes = plt.subplots(2, 3, figsize=(16, 10))
full = (10, 145, -600, 540)
detail = (18, 104, -25, 135)
outside = int(((train[FEATURES[0]] < detail[0]) | (train[FEATURES[0]] > detail[1]) |
               (train[FEATURES[1]] < detail[2]) | (train[FEATURES[1]] > detail[3])).sum())
for col, C in enumerate([.01, 1, 100]):
    model = make_model('linear', C).fit(train[FEATURES], train.abnormal)
    for row, bounds in enumerate([full, detail]):
        ax = axes[row, col]
        x0,x1,y0,y1 = bounds
        xx,yy = np.meshgrid(np.linspace(x0,x1,300),np.linspace(y0,y1,300))
        score = model.decision_function(pd.DataFrame(np.c_[xx.ravel(),yy.ravel()],columns=FEATURES)).reshape(xx.shape)
        ax.contourf(xx,yy,score>=0,levels=[-.5,.5,1.5],colors=['#d7ece9','#fae5d5'])
        levels = [v for v in [-1,0,1] if score.min() < v < score.max()]
        if levels:
            cs = ax.contour(xx,yy,score,levels=levels,colors=['#193638' if v==0 else '#52686a' for v in levels],linestyles=['-' if v==0 else '--' for v in levels])
            if row == 0:
                ax.clabel(cs,fmt=lambda v:f'f={v:g}',fontsize=9)
        for cls,color,marker in [(0,'#087c77','o'),(1,'#b75d24','^')]:
            points=train[train.abnormal==cls]
            ax.scatter(points[FEATURES[0]],points[FEATURES[1]],c=color,marker=marker,s=19,alpha=.8)
        sv=train.iloc[model.named_steps['svc'].support_]
        ax.scatter(sv[FEATURES[0]],sv[FEATURES[1]],s=46,facecolors='none',edgecolors='#193638',linewidths=.65)
        ax.set(xlim=(x0,x1),ylim=(y0,y1),xlabel='Pelvic incidence (source scale)',
               title=f'({chr(97+row*3+col)}) C={C:g} | '+('Full view: 186 records' if row==0 else f'Detail: {186-outside} visible, {outside} outside'))
        if col == 0: ax.set_ylabel('Degree of spondylolisthesis (source scale)')
        ax.grid(alpha=.15)
        if row == 0:
            ax.add_patch(Rectangle((detail[0],detail[2]),detail[1]-detail[0],detail[3]-detail[2],fill=False,edgecolor='#7151a3',linewidth=1.5,linestyle=':'))
            ax.text(.025,.025,'Dotted box = detail view below',transform=ax.transAxes,fontsize=9,color='#65418e')
        if row == 1 and col == 0:
            ax.text(.04,.08,'f=0 and f=-1 are below this view',transform=ax.transAxes,fontsize=9,
                    bbox=dict(facecolor='white',alpha=.85,edgecolor='none'))
handles=[Line2D([],[],color='#087c77',marker='o',linestyle='none',label='NO: normal'),
         Line2D([],[],color='#b75d24',marker='^',linestyle='none',label='AB: abnormal'),
         Line2D([],[],color='#193638',marker='o',markerfacecolor='none',linestyle='none',label='Support vector'),
         Line2D([],[],color='#193638',label='Boundary: f=0'),
         Line2D([],[],color='#52686a',linestyle='--',label='References: f=+/-1'),
         Patch(facecolor='#d7ece9',label='Predicted NO'),Patch(facecolor='#fae5d5',label='Predicted AB')]
fig.legend(handles=handles,loc='lower center',ncol=4,frameon=False,bbox_to_anchor=(.5,.005),fontsize=10)
fig.suptitle('Linear SVM: full views above, corresponding detail views below',fontsize=17,y=.985)
fig.subplots_adjust(left=.065,right=.985,top=.93,bottom=.13,hspace=.30,wspace=.22)
fig.savefig(OUT/'d-linear-six-panels.png',dpi=190)
fig.savefig(OUT/'d-linear-six-panels.pdf')
plt.close(fig)
print(f'Saved six-panel figure; detail excludes {outside} records; shared limits within each row.')
