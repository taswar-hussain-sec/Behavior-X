"""Identity-blind comparison kernel for batches or a single challenge."""
import numpy as np
from ml.features.timing import NAMES

COLUMNS = ["delta_"+k for k in NAMES]
D = len(NAMES)


def floors(training):
    center, mad = np.split(training,2,axis=1)
    spread = np.nanpercentile(center,[25,75],axis=0)
    typical = np.array([np.median(v[v>0]) if np.any(v>0) else 0. for v in mad.T])
    out = np.maximum(.5*1.4826*typical,.1*(spread[1]-spread[0])/1.349)
    if not np.all(np.isfinite(out)&(out>0)):
        raise ValueError("Degenerate training scale")
    return out


def compare(x,profile,floor,method="robust"):
    x,profile,floor = [np.asarray(a,dtype=float) for a in (x,profile,floor)]
    if (x.shape[-1]!=D or profile.shape[:-1]!=x.shape[:-1] or profile.shape[-1] not in (D,2*D)
            or floor.shape!=(D,) or not np.all(np.isfinite(floor)&(floor>0))
            or np.isinf(profile).any() or np.isinf(x).any()):
        raise ValueError("Invalid timing input")
    center = profile[...,:D]
    with np.errstate(over="raise",divide="raise",invalid="raise"):
        delta = abs(x-center)
        if method=="absolute":
            return delta
        if method=="relative":
            return 2*delta/(abs(x)+abs(center)+floor)
        if method!="robust":
            raise ValueError(method)
        scale = floor
        if profile.shape[-1]==2*D:
            mad = profile[...,D:]
            if (mad<0).any():
                raise ValueError("Negative MAD")
            scale = np.fmax(1.4826*mad,floor)
        return delta/scale


def indicators(x,profile):
    return np.stack([np.isnan(x),np.isnan(profile[...,:D])],axis=-1)


def aggregate(values):
    return np.nanmedian(values,axis=-1)
