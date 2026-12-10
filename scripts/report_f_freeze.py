"""Select configs using the predefined validation grid, with test labels closed."""
from pathlib import Path
import os
import sys
import json
import hashlib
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
from matplotlib.patches import Rectangle
from lab_utils import (load_development, make_model, assess, select_validation_configs,
                       C_GRID, RBF_C, GAMMA_GRID, FEATURES)

train, validation = load_development()
rows = []
settings = [('linear', C, .1) for C in C_GRID]
settings += [('rbf', C, g) for C in RBF_C for g in GAMMA_GRID]
for kernel, C, gamma in settings:
    model = make_model(kernel, C, gamma).fit(train[FEATURES], train.abnormal)
    assert model.named_steps['svc'].fit_status_ == 0
    rows.append(assess(model, train, validation, kernel=kernel, C=C, gamma=gamma))
grid = pd.DataFrame(rows)
configs = select_validation_configs(grid)
selected = []
for family, (kernel, C, gamma) in configs.items():
    row = grid[(grid.kernel == kernel) & (grid.C == C) & (grid.gamma == gamma)].iloc[0]
    # Independent recall-based check of the reported balanced accuracy.
    tn,fp,fn,tp = [int(row['val_'+key]) for key in ['TN','FP','FN','TP']]
    assert np.isclose(row.val_balanced_accuracy, .5*(tn/(tn+fp)+tp/(tp+fn)))
    selected.append(dict(family=family, kernel=kernel, C=C,
                         gamma=gamma if kernel=='rbf' else None,
                         validation_balanced_accuracy=float(row.val_balanced_accuracy),
                         TN=tn, FP=fp, FN=fn, TP=tp))
record = dict(features=FEATURES, scaler_fit='training records only (n=186)',
              split='fixed course train/validation/test = 186/62/62; seed 9',
              selection_rule='Within each family maximize validation balanced accuracy; ties: smaller C, then smaller gamma',
              linear_C=C_GRID, rbf_C=RBF_C, rbf_gamma=GAMMA_GRID,
              selected=selected, prediction_threshold=0, refit_with_validation=False,
              interpretation_questions=['How many normal/abnormal test records are misclassified?',
                                        'Why does same-source performance not confirm performance at a new hospital?'],
              input_sha256={str(p.relative_to(BASE)):hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in [BASE/'data/student/train.csv', BASE/'data/student/validation.csv']},
              test_labels_read=False)
grid.to_csv(OUT/'f-validation-grid.csv', index=False)
pd.DataFrame(selected).to_csv(OUT/'f-frozen-configs.csv',index=False)
(OUT/'f-frozen-configs.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')

fig,(ax1,ax2)=plt.subplots(1,2,figsize=(12,5.3),gridspec_kw={'width_ratios':[1,1.3]},layout='constrained')
linear=grid[grid.kernel=='linear'].sort_values('C')
ax1.plot(linear.C,linear.val_balanced_accuracy,marker='o',color='#087c77')
for _,row in linear.iterrows():
    ax1.annotate(f'{row.val_balanced_accuracy:.3f}',(row.C,row.val_balanced_accuracy),
                 xytext=(0,8),textcoords='offset points',ha='center',fontsize=9)
winner=selected[0]
ax1.scatter(winner['C'],winner['validation_balanced_accuracy'],s=150,facecolors='none',edgecolors='#b75d24',linewidths=2,zorder=3)
ax1.axhline(.5,linestyle='--',color='gray',label='Always predict AB: 0.500')
ax1.set(xscale='log',xlabel='Linear C',ylabel='Validation balanced accuracy',ylim=(.45,.88),title='Linear: compare five predefined C values')
ax1.grid(alpha=.2)
ax1.legend(fontsize=9,loc='upper left')
matrix=grid[grid.kernel=='rbf'].pivot(index='gamma',columns='C',values='val_balanced_accuracy').reindex(index=GAMMA_GRID,columns=RBF_C)
values=matrix.to_numpy()
im=ax2.imshow(values,cmap='YlGnBu',vmin=.45,vmax=.85,aspect='auto')
for i in range(len(GAMMA_GRID)):
    for j in range(len(RBF_C)):
        ax2.text(j,i,f'{values[i,j]:.3f}',ha='center',va='center',color='white' if values[i,j]>.73 else 'black',fontsize=11)
winner=selected[1]
i=GAMMA_GRID.index(winner['gamma']); j=RBF_C.index(winner['C'])
ax2.add_patch(Rectangle((j-.48,i-.48),.96,.96,fill=False,edgecolor='#f28e2b',linewidth=3))
ax2.set(xticks=range(len(RBF_C)),xticklabels=[f'{v:g}' for v in RBF_C],
        yticks=range(len(GAMMA_GRID)),yticklabels=[f'{v:g}' for v in GAMMA_GRID],
        xlabel='RBF C',ylabel='RBF gamma',title='RBF: 16 predefined settings (validation only)')
fig.colorbar(im,ax=ax2,label='Validation balanced accuracy',shrink=.8)
fig.suptitle('Configuration selection within each family | orange marks selected setting',fontsize=13)
fig.savefig(OUT/'f-validation-selection.png',dpi=190)
fig.savefig(OUT/'f-validation-selection.pdf')
plt.close(fig)
print(pd.DataFrame(selected).to_string(index=False))
print(matrix.to_string())
print('Test labels remain closed; configs recorded before test evaluation.')
