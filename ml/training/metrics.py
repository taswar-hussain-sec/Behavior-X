import numpy as np
from sklearn.metrics import roc_curve,auc,average_precision_score


def metrics(y,s,threshold):
    accept = s>=threshold
    pos = y==1
    tp = int((accept&pos).sum())
    fp = int((accept&~pos).sum())
    tn = int((~accept&~pos).sum())
    fn = int((~accept&pos).sum())
    far = fp/(fp+tn)
    frr = fn/(tp+fn)
    return dict(threshold=float(threshold),matrix=[[tn,fp],[fn,tp]],accuracy=(tp+tn)/len(y),
                balanced_accuracy=1-(far+frr)/2,precision=tp/(tp+fp) if tp+fp else None,
                recall=1-frr,specificity=1-far,f1=2*tp/(2*tp+fp+fn),far=far,frr=frr)


def evaluate(y,s,threshold=None):
    if not np.isfinite(s).all() or len(np.unique(y))!=2:
        raise ValueError("Invalid scores or labels")
    far,tpr,t = roc_curve(y,s,drop_intermediate=False)
    t[0] = np.nextafter(float(np.max(s)),np.inf)
    frr = 1-tpr
    diff = far-frr
    j = np.searchsorted(diff,0.)
    rate = np.interp(0,diff[j-1:j+1],far[j-1:j+1])
    out = dict(n=len(y),roc_auc=float(auc(far,tpr)),average_precision=float(average_precision_score(y,s)),eer=float(rate))
    if threshold is None:
        indices = {"balanced":np.argmax(np.round(tpr-far,14)),"eer_point":np.argmin(abs(diff))}
        for cap in (.05,.01):
            best = np.max(tpr[far<=cap])
            indices[f"far{int(cap*100)}"] = np.flatnonzero((tpr==best)&(far<=cap))[0]
        out["points"] = {k:metrics(y,s,t[i]) for k,i in indices.items()}
        out["points"]["default"] = metrics(y,s,.5)
    else:
        out["at_validation_threshold"] = metrics(y,s,threshold)
    return out
