"""Reproduce worksheet A and B only; never read test labels or run C-F."""
from pathlib import Path
import os
import sys
import json
import hashlib
import importlib.metadata as metadata

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / '.tmp' / 'svm' / 'report'
OUT.mkdir(parents=True, exist_ok=True)
os.environ.setdefault('MPLCONFIGDIR', str(OUT / 'matplotlib'))
sys.dont_write_bytecode = True

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from packaging.requirements import Requirement


def main():
    versions = {}
    for line in (BASE / 'requirements.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        requirement = Requirement(line)
        version = metadata.version(requirement.name)
        assert requirement.specifier.contains(version), (line, version)
        versions[requirement.name] = version
    assert sys.version_info >= (3, 11)
    # Check notebook dependencies import successfully, beyond package metadata.
    import jupyterlab
    import ipykernel

    train = pd.read_csv(BASE / 'data/student/train.csv')
    validation = pd.read_csv(BASE / 'data/student/validation.csv')
    features = ['pelvic_incidence', 'degree_spondylolisthesis']
    audit = {}
    for name, frame in [('train', train), ('validation', validation)]:
        assert frame.abnormal.isin([0, 1]).all()
        assert np.isfinite(frame[features].to_numpy()).all()
        audit[name] = dict(n=len(frame), missing=int(frame.isna().sum().sum()),
                           duplicate_ids=int(frame.sample_id.duplicated().sum()),
                           duplicate_feature_pairs=int(frame.duplicated(features).sum()),
                           normal=int((frame.abnormal == 0).sum()),
                           abnormal=int((frame.abnormal == 1).sum()))
    assert set(train.sample_id).isdisjoint(validation.sample_id)
    assert audit['train']['n'] == 186 and audit['validation']['n'] == 62
    # Independent pandas recomputation agrees with the PowerShell audit.
    old_audit = OUT / 'a-audit.json'
    if old_audit.exists():
        old = json.loads(old_audit.read_text(encoding='utf-8-sig'))
        for row in old['summary']:
            current = audit[row['dataset']]
            for key in ['n', 'normal', 'abnormal', 'duplicate_ids', 'duplicate_feature_pairs']:
                assert current[key] == row[key]
            assert current['missing'] == row['missing_cells']

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), layout='constrained')
    for ax in axes:
        for cls, color, marker in [(0, '#087c77', 'o'), (1, '#b75d24', '^')]:
            rows = train[train.abnormal == cls]
            ax.scatter(rows[features[0]], rows[features[1]], color=color,
                       marker=marker, alpha=.7, s=24, label=['NO (60)', 'AB (126)'][cls])
        ax.set_xlabel('Pelvic incidence (source scale)')
        ax.set_ylabel('Degree of spondylolisthesis (source scale)')
        ax.grid(alpha=.2)
        ax.legend(fontsize=8)
    axes[0].set_title('A. All 186 training records; full extent')
    extreme = train.loc[train.degree_spondylolisthesis.idxmax()]
    axes[0].annotate(extreme.sample_id, (extreme[features[0]], extreme[features[1]]),
                     xytext=(-35, -8), textcoords='offset points')
    outside = int((train.degree_spondylolisthesis > 60).sum())
    axes[1].set_ylim(-15, 60)
    axes[1].set_title(f'B. Detail view; {outside} records above view, all retained')
    fig.savefig(OUT / 'a-training-scatter.png', dpi=180)
    plt.close(fig)

    normal = train[(train.abnormal == 0) & (train.degree_spondylolisthesis < 5)].sort_values('sample_id').head(4)
    abnormal = train[(train.abnormal == 1) & (train.degree_spondylolisthesis > 30)].sort_values('sample_id').head(4)
    subset = pd.concat([normal, abnormal], ignore_index=True)
    scaler = StandardScaler().fit(train[features])
    z = scaler.transform(subset[features])
    y = subset.abnormal.to_numpy()
    ym = 2 * y - 1
    model = SVC(kernel='linear', C=10000, tol=1e-9, max_iter=200000).fit(z, y)
    assert model.fit_status_ == 0
    w, b = model.coef_[0], float(model.intercept_[0])
    norm = float(np.linalg.norm(w))
    scores = model.decision_function(z)
    np.testing.assert_allclose(scores, z @ w + b, atol=1e-8, rtol=0)
    assert float((ym * scores).min()) >= 1 - 1e-5
    candidates = []
    for offset in [-.6, 0., .6]:
        signed = ym * (z @ w + b + offset) / norm
        candidates.append(dict(offset=offset, training_errors=int((signed < 0).sum()),
                               min_signed_distance=float(signed.min()),
                               nearest_ids=','.join(subset.loc[np.isclose(signed, signed.min(), atol=1e-6, rtol=0), 'sample_id'])))
    candidates = pd.DataFrame(candidates)
    candidates.to_csv(OUT / 'b-candidates.csv', index=False, encoding='utf-8-sig')
    subset['z1'], subset['z2'] = z[:, 0], z[:, 1]
    subset['score'] = scores
    subset['distance'] = abs(scores) / norm
    subset['support'] = np.isin(np.arange(len(y)), model.support_)
    subset.to_csv(OUT / 'b-eight-points.csv', index=False, encoding='utf-8-sig')

    # Worksheet's rounded numbers are hand-calculation inputs, distinct from full precision.
    rounded_w = np.array([.7287, .7492])
    rounded_z = np.array([.7108, .6700])
    rounded_f = float(rounded_w @ rounded_z - .0200)
    # Scalar arithmetic provides an independent check of the dot product.
    assert abs(rounded_f - (.7287 * .7108 + .7492 * .6700 - .0200)) < 1e-14
    rounded_norm = float(np.linalg.norm(rounded_w))
    np.testing.assert_allclose((z @ (3 * w) + 3 * b) / np.linalg.norm(3 * w),
                               (z @ w + b) / norm, atol=1e-12, rtol=0)
    full_v061 = subset[subset.sample_id == 'V061'].iloc[0]
    result = dict(
        environment=dict(python=sys.version, executable=sys.executable, packages=versions),
        audit=audit,
        input_sha256={str(p.relative_to(BASE)): hashlib.sha256(p.read_bytes()).hexdigest()
                      for p in [BASE / 'data/student/train.csv', BASE / 'data/student/validation.csv']},
        worksheet_rounded=dict(f=rounded_f, norm=rounded_norm,
                               distance=abs(rounded_f) / rounded_norm, predicted_class=int(rounded_f >= 0)),
        fitted=dict(w=w.tolist(), b=b, norm=norm, half_width=1 / norm, width=2 / norm,
                    min_yf=float((ym * scores).min()), V061_score=float(full_v061.score),
                    V061_distance=float(full_v061.distance)),
        candidates=candidates.to_dict(orient='records'),
    )
    (OUT / 'ab-results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')

    fig, ax = plt.subplots(figsize=(7, 6), layout='constrained')
    for cls, color, marker in [(0, '#087c77', 'o'), (1, '#b75d24', '^')]:
        mask = y == cls
        ax.scatter(z[mask, 0], z[mask, 1], c=color, marker=marker, s=45, label=['NO', 'AB'][cls])
    for i, row in subset.iterrows():
        ax.annotate(row.sample_id, z[i], xytext=(5, 5), textcoords='offset points', fontsize=9)
    xx = np.linspace(-2.1, 1.8, 150)
    for offset, color in [(-.6, '#9c562b'), (0., '#193638'), (.6, '#5c7b9c')]:
        ax.plot(xx, -(w[0] * xx + b + offset) / w[1], color=color,
                label=f'b offset {offset:+.1f}')
    ax.set(xlabel='z1: standardized pelvic incidence',
           ylabel='z2: standardized spondylolisthesis',
           title='Eight deliberately selected training records; three zero-error lines',
           xlim=(-2.1, 1.8), ylim=(-1.3, 2.2), aspect='equal')
    ax.legend(fontsize=8)
    ax.grid(alpha=.2)
    fig.savefig(OUT / 'b-three-lines.png', dpi=180)
    plt.close(fig)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
