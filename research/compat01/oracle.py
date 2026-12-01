"""Independent scalar evaluator. Never imported by optimizer/model."""
import math
import numpy as np

def targets(x, basis, coeff):
    return np.array([sum(float(coeff[j])*math.tanh(sum(float(row[k])*float(basis[k,j]) for k in range(8))) for j in range(3)) for row in x])

def nmse(pred, truth):
    n=sum((float(a)-float(b))**2 for a,b in zip(pred,truth))
    d=sum(float(b)**2 for b in truth)
    return n/max(d,1e-30)
