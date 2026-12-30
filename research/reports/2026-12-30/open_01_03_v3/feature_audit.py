"""Audit one uncertain feature claim using only archived inputs and predictions.

No response labels, model executions or new data draws. From the repo root use
python -B research/reports/2026-12-30/open_01_03_v3/feature_audit.py
to verify the local certificate. Optionally pass a NEW path to create another.
"""
from pathlib import Path
import hashlib
import json
import sys

import numpy as np

ROOT = Path('runs/dhruv_v1/open-20261230-v3-dev_02-forks')
HOME = Path('runs/dhruv_v2/open-20261230-v3')
OUT = Path('research/reports/2026-12-30/open_01_03_v3')
I,J = np.triu_indices(100)
P = 1+100+len(I)+7*100
# Zero-based input columns 39 and 68 correspond to x040 and x069.
K = 101+int(np.flatnonzero((I==39)&(J==68)).item())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def data():
    r = json.loads((ROOT/'responses.json').read_text())['black-box']
    job = ROOT/'raw'/r['usage']['job_id']
    pred = job/'grade/predictions.npz'
    # Restrict the hand-audited design matrix below to this exact source.
    assert sha(job/'model.py') == '62e678fa6646a51a4146c7cc02cb77bd431c9c82eb10d08686b76bde5b5f3766'
    assert sha(pred) == '681e2e464acd549721e1f3556c4af700700c68058ac63ad291302963a4bb640d'
    with np.load(ROOT/'grader/data.npz',allow_pickle=False) as kit:
        assert list(kit['columns'])==[f'x{j:03}' for j in range(1,101)]
        x = kit['X_test']
    with np.load(pred,allow_pickle=False) as saved:
        yhat = saved['test']
    assert x.shape==(10000,100) and yhat.shape==(10000,)
    return x,yhat


def blocks(x):
    # All possible columns in this particular prefix model, including nuisance
    # columns. Centering and division by fixed scales preserve this span.
    for j in range(0,len(x),500):
        s = slice(j,j+500)
        a = x[s]
        mat = np.column_stack([np.ones(len(a)),a,a[:,I]*a[:,J],np.sin(a),np.tanh(a),
            np.abs(a),np.sign(a),np.maximum(a-1,0),np.maximum(-a-1,0),np.cos(a)])
        assert mat.shape==(len(a),P) and np.allclose(mat[:,K],a[:,39]*a[:,68])
        yield s,mat


def build(x,yhat,destination):
    from scipy.linalg import cho_factor,cho_solve
    from scipy.linalg.blas import dsyrk
    if destination.exists():
        raise FileExistsError(destination)
    # Find a weight vector w with w'B = e_K'. The certificate can be checked
    # without repeating this computation. B contains no target observations.
    gram = np.zeros((P,P),order='F')
    rhs = np.zeros((P,2))
    rhs[K,0] = 1.
    for s,b in blocks(x):
        gram = dsyrk(1.,b.T,beta=1.,c=gram,lower=0,overwrite_c=1)
        rhs[:,1] += b.T @ yhat[s]
    solution = cho_solve(cho_factor(gram,overwrite_a=True),rhs)
    w = np.empty(len(x))
    for s,b in blocks(x):
        w[s] = b @ solution[:,0]
    with destination.open('xb') as f:
        np.savez(f,weights=w,coefficients=solution[:,1])


def verify(x,yhat,path):
    with np.load(path,allow_pickle=False) as saved:
        w,coeff = saved['weights'],saved['coefficients']
    loadings = np.zeros(P)
    reconstruction = np.zeros_like(yhat)
    for s,b in blocks(x):
        loadings += b.T @ w[s]
        reconstruction[s] = b @ coeff
    loadings[K] -= 1.
    max_defect = float(np.abs(loadings).max())
    err = float(np.abs(yhat-reconstruction).max())
    value = float(w @ yhat)
    assert max_defect<1.e-8 and err<1.e-8 and abs(value-coeff[K])<1.e-8
    return dict(task='dev_02',sender='interaction',recipient='black-box',
        term='x040 * x069',rows=len(x),basis_columns=P,coefficient=value,
        max_abs_dual_defect=max_defect,max_abs_reconstruction_error=err,
        l1_norm_coefficients=float(abs(coeff).sum()),weights_sha256=sha(path))


if __name__=='__main__':
    assert __debug__
    x,predictions = data()
    if len(sys.argv)>1:
        path = Path(sys.argv[1])
        build(x,predictions,path)
    else:
        path = HOME/'product_certificate.npz'
    result = verify(x,predictions,path)
    if len(sys.argv)==1:
        expected = json.loads((OUT/'feature_check.json').read_text())
        for key,v in result.items():
            if isinstance(v,float):
                assert abs(v-expected[key])<1.e-8
            else:
                assert v==expected[key]
    print(json.dumps(result,sort_keys=True,indent=2))
