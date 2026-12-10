"""Worksheet F unit/scaling experiment only. Does not read test data."""
from pathlib import Path
import os
import sys
import json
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
from sklearn.preprocessing import StandardScaler
from lab_utils import load_development, make_model, assess, svc_of, scaling_experiment, FEATURES

train, validation = load_development()
tr2, va2 = train.copy(), validation.copy()
tr2[FEATURES[0]] *= 100
va2[FEATURES[0]] *= 100
rows, scores = [], {}
for scaled in [False, True]:
    for unit, tr, va in [('original', train, validation), ('x1_times_100', tr2, va2)]:
        model = make_model('rbf', 1., .1, scaled).fit(tr[FEATURES], tr.abnormal)
        assert svc_of(model).fit_status_ == 0
        scores[scaled, unit] = model.decision_function(va[FEATURES])
        rows.append(assess(model, tr, va, scaled=scaled, unit=unit, C=1, gamma=.1))
table = pd.DataFrame(rows)
table.to_csv(OUT/'f-scaling.csv', index=False)
diffs = {str(s): float(np.max(np.abs(scores[s,'original']-scores[s,'x1_times_100']))) for s in [False, True]}
# Compare against the supplied course helper's independent experiment loop.
reference, reference_diffs = scaling_experiment(train, validation)
np.testing.assert_allclose(table.val_balanced_accuracy, reference.val_balanced_accuracy)
np.testing.assert_allclose(list(diffs.values()), list(reference_diffs.values()), atol=1e-12)
scaler = StandardScaler().fit(train[FEATURES])
scaler2 = StandardScaler().fit(tr2[FEATURES])
max_z_diff = float(np.max(np.abs(scaler.transform(validation[FEATURES])-scaler2.transform(va2[FEATURES]))))
assert max_z_diff < 1e-12
counts = {str(s): int(np.sum((scores[s,'original']>=0)!=(scores[s,'x1_times_100']>=0))) for s in [False,True]}
result = dict(max_validation_score_difference=diffs, changed_validation_predictions=counts,
              max_standardized_validation_coordinate_difference=max_z_diff)
(OUT/'f-scaling-checks.json').write_text(json.dumps(result, indent=2), encoding='utf-8')

fig, axes = plt.subplots(2,2,figsize=(12,8.5))
colors = np.where(validation.abnormal.to_numpy()==0,'#087c77','#b75d24')
for col, scaled in enumerate([False, True]):
    a,b = scores[scaled,'original'], scores[scaled,'x1_times_100']
    ax=axes[0,col]
    ax.scatter(a,b,c=colors,s=32,alpha=.8)
    low,high = min(a.min(),b.min()),max(a.max(),b.max())
    pad=.1*max(high-low,.01)
    ax.plot([low-pad,high+pad],[low-pad,high+pad],color='#52686a',linestyle='--',label='Identical scores')
    ax.set(xlim=(low-pad,high+pad),ylim=(low-pad,high+pad),xlabel='Validation score: original units',
           ylabel='Validation score: x1 multiplied by 100',title='Train standardization' if scaled else 'No standardization')
    ax.legend(fontsize=9)
    ax.grid(alpha=.2)
    ax=axes[1,col]
    order=np.argsort(validation.sample_id.to_numpy())
    index=np.arange(1,len(a)+1)
    ax.plot(index,a[order],color='#087c77',marker='o',markersize=3,linewidth=1,label='Original units')
    ax.plot(index,b[order],color='#b75d24',marker='x',markersize=4,linewidth=1,linestyle='--',label='x1 multiplied by 100')
    ax.axhline(0,color='#52686a',linewidth=.8)
    ax.set(xlabel='Validation record (sorted by sample ID)',ylabel='Decision score',
           title=f'Max absolute score difference: {diffs[str(scaled)]:.3g}')
    ax.grid(alpha=.2)
    ax.legend(fontsize=9)
fig.suptitle('Same information, changed units | RBF C=1, gamma=0.1 | all 62 validation records',fontsize=14)
fig.tight_layout(rect=(0,0,1,.95))
fig.savefig(OUT/'f-scaling-score-comparison.png',dpi=180)
fig.savefig(OUT/'f-scaling-score-comparison.pdf')
plt.close(fig)
print(table[['scaled','unit','train_errors','train_balanced_accuracy','val_balanced_accuracy']].to_string(index=False))
print(json.dumps(result,indent=2))
