"""Reproduce worksheet C-D, retaining data and keeping test labels closed."""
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
from lab_utils import load_development, geometry_experiment, make_model, assess, draw_boundary, FEATURES


def main():
    train, validation = load_development()
    geo = geometry_experiment(train)
    geo['changes'].to_csv(OUT / 'c-deletion.csv', index=False)
    geo['contradiction'].to_csv(OUT / 'c-contradiction.csv', index=False)
    rows = []
    for C in [.01, .1, 1, 10, 100]:
        model = make_model('linear', C).fit(train[FEATURES], train.abnormal)
        assert model.named_steps['svc'].fit_status_ == 0
        row = assess(model, train, validation, C=C)
        row['sum_hinge'] = row['mean_hinge'] * len(train)
        # Independent score/geometry checks in standardized coordinates.
        scaler, svc = model.named_steps['standardscaler'], model.named_steps['svc']
        scores = scaler.transform(train[FEATURES]) @ svc.coef_[0] + svc.intercept_[0]
        np.testing.assert_allclose(scores, model.decision_function(train[FEATURES]), atol=1e-7)
        assert np.isclose(row['linear_width'], 2 / np.sqrt(np.sum(svc.coef_[0] ** 2)))
        rows.append(row)
        if C in [.01, 1, 100]:
            fig = draw_boundary(model, train, title=f'Linear SVM: C={C:g}')
            fig.savefig(OUT / f'd-linear-C-{C:g}.png', dpi=160)
            plt.close(fig)
    table = pd.DataFrame(rows)
    assert np.all(np.diff(table.sum_hinge) <= 1e-5)
    assert np.all(np.diff(table.linear_width) <= 1e-5)
    table.to_csv(OUT / 'd-linear.csv', index=False)
    result = {'deletion': geo['changes'].to_dict(orient='records'),
              'contradiction': geo['contradiction'].to_dict(orient='records'),
              'linear': table.to_dict(orient='records')}
    (OUT / 'cd-results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(geo['contradiction'].to_string(index=False))
    print(table[['C','linear_width','mean_hinge','sum_hinge','train_errors','n_sv','val_balanced_accuracy']].to_string(index=False))


if __name__ == '__main__':
    main()
