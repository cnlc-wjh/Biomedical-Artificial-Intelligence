"""Evaluate recorded configurations; never search parameters using test results."""
from pathlib import Path
import os
import sys
import json
import hashlib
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
from lab_utils import make_model, FEATURES, metrics

freeze_path = OUT / 'f-frozen-configs.json'
freeze_bytes = freeze_path.read_bytes()
record = json.loads(freeze_bytes)
assert record['features'] == FEATURES
assert record['prediction_threshold'] == 0
assert record['refit_with_validation'] is False
for path, digest in record['input_sha256'].items():
    assert hashlib.sha256((BASE/path).read_bytes()).hexdigest() == digest
train = pd.read_csv(BASE/'data/student/train.csv')
validation = pd.read_csv(BASE/'data/student/validation.csv')
test_x = pd.read_csv(BASE/'data/student/locked-test-features.csv')
test_y = pd.read_csv(BASE/'data/teacher/locked-test-labels.csv')
test = test_x.merge(test_y, on='sample_id', validate='one_to_one')
assert len(test) == len(test_x) == len(test_y) == 62
assert set(test.sample_id).isdisjoint(train.sample_id)
assert set(test.sample_id).isdisjoint(validation.sample_id)
assert int((test.abnormal == 0).sum()) == 20
assert int((test.abnormal == 1).sum()) == 42
rows = []
predictions = test[['sample_id','abnormal']].copy()
for setting in record['selected']:
    model = make_model(setting['kernel'], setting['C'], setting['gamma'] or .1)
    model.fit(train[FEATURES], train.abnormal)
    assert model.named_steps['svc'].fit_status_ == 0
    score = model.decision_function(test[FEATURES])
    result = metrics(test.abnormal, score)
    result.update(family=setting['family'], C=setting['C'], gamma=setting['gamma'],
                  validation_balanced_accuracy=setting['validation_balanced_accuracy'])
    # Check all confusion counts directly from labels, independent of sklearn's matrix.
    truth = test.abnormal.to_numpy()
    prediction = (score >= 0).astype(int)
    for key, actual, predicted in [('TN',0,0),('FP',0,1),('FN',1,0),('TP',1,1)]:
        assert result[key] == int(((truth == actual) & (prediction == predicted)).sum())
    assert np.isclose(result['balanced_accuracy'], .5*(result['TN']/20+result['TP']/42))
    rows.append(result)
    predictions[setting['family']+'_score'] = score
    predictions[setting['family']+'_prediction'] = prediction
assert freeze_path.read_bytes() == freeze_bytes
table = pd.DataFrame(rows)
table.to_csv(OUT/'f-test-metrics.csv',index=False)
predictions.to_csv(OUT/'f-test-predictions.csv',index=False)
audit = dict(freeze_sha256=hashlib.sha256(freeze_bytes).hexdigest(),
             test_labels_read=True,training_n=186,test_n=62,
             parameters_changed_after_test=False,results=rows,
             teacher_prechecked_test=True)
(OUT/'f-test-evaluation.json').write_text(json.dumps(audit,indent=2),encoding='utf-8')
fig,axes=plt.subplots(1,2,figsize=(11,4.8),layout='constrained')
for ax,row in zip(axes,rows):
    matrix=np.array([[row['TN'],row['FP']],[row['FN'],row['TP']]])
    ax.imshow(matrix,cmap='Blues',vmin=0,vmax=42)
    names=[['TN: correct normal','FP: normal as abnormal'],['FN: abnormal as normal','TP: correct abnormal']]
    for i in range(2):
        for j in range(2):
            ax.text(j,i,f'{matrix[i,j]}\n{names[i][j]}',ha='center',va='center',fontsize=10,color='white' if matrix[i,j]>23 else '#193638')
    config=f"C={row['C']:g}" + (f", gamma={row['gamma']:g}" if row['gamma'] is not None else '')
    ax.set(xticks=[0,1],xticklabels=['Predicted NO','Predicted AB'],yticks=[0,1],yticklabels=['Actual NO (20)','Actual AB (42)'],
           xlabel='Predicted class',ylabel='Actual class',
           title=f"{row['family']} | {config}\nTest balanced accuracy: {row['balanced_accuracy']:.3f}")
fig.suptitle('Frozen configurations: same 62 held-out records | fitted on original 186 training records',fontsize=12)
fig.savefig(OUT/'f-test-confusion-matrices.png',dpi=180)
fig.savefig(OUT/'f-test-confusion-matrices.pdf')
plt.close(fig)
print(table[['family','TN','FP','FN','TP','sensitivity','specificity','accuracy','balanced_accuracy','roc_auc']].to_string(index=False))
