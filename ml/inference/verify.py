"""Standalone inference from a trusted local bundle, without dataset access."""
import joblib
import numpy as np
from ml.comparisons.distance import compare,COLUMNS


class Prep:
    def __init__(self,linear,indicators=False,drop=False):
        self.linear = linear
        self.indicators = indicators
        self.keep = [i for i,k in enumerate(COLUMNS) if not drop or k not in ("delta_positive_max","delta_overlap_max")]

    def fit(self,x):
        if self.linear:
            self.medians = np.array([np.nanmedian(x[:,i]) for i in self.keep])
            if not np.isfinite(self.medians).all():
                raise ValueError("No training support")
            self.ind = np.flatnonzero([np.isnan(x[:,i]).any() for i in self.keep]) if self.indicators else []
            from sklearn.preprocessing import StandardScaler
            self.scaler = StandardScaler()
            for i in range(0,len(x),10000):
                self.scaler.partial_fit(self.raw(x[i:i+10000]))
        return self

    def raw(self,x):
        z = np.array(x[:,self.keep],dtype=np.float32,order="C")
        if not self.linear:
            return z
        mask = np.isnan(z)
        np.copyto(z,self.medians,where=mask)
        np.log1p(z,out=z)
        return np.column_stack((z,mask[:,self.ind])) if len(self.ind) else z

    def transform(self,x):
        z = self.raw(x)
        return self.scaler.transform(z,copy=False) if self.linear else z


def scores(bundle,x):
    x = np.atleast_2d(np.asarray(x,dtype=np.float32))
    if x.shape[1]!=58 or np.isinf(x).any() or (x<0).any():
        raise ValueError("Invalid comparison")
    return bundle["model"].predict_proba(bundle["prep"].transform(x))[:,1]


def load(path):
    b = joblib.load(path)
    if b["columns"]!=COLUMNS or b["representation"]!="robust_v1":
        raise ValueError("Incompatible artifact")
    return b


def verify(bundle,probe,profile):
    x = np.asarray(probe,dtype=float)
    m = np.asarray(profile,dtype=float)
    if m.shape!=x.shape[:-1]+(116,) or x.shape[-1]!=58:
        raise ValueError("Expected a five-attempt profile per probe")
    values = compare(x,m,bundle["floors"])
    if np.isnan(values).all(axis=-1).any():
        raise ValueError("No comparable measurements")
    s = scores(bundle,values)
    return s,s>=bundle["threshold"]
