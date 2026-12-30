"""Weighted tied-score metrics from sealed predictions. No model calls."""
import json
import numpy as np
from sklearn.metrics import roc_auc_score,average_precision_score,confusion_matrix
from tqdm import trange
from .final import cached,T,RUN,FINAL,check,read,peak,guard,sha,PROTOCOL,HASH


def weighted(pos,neg,k):
    pos = pos/pos.sum()
    neg = neg/neg.sum()
    tp,fp = np.cumsum(pos),np.cumsum(neg)
    recall,far = tp[k-1],fp[k-1]
    precision = recall/(recall+far)
    acc = (1+recall-far)/2
    diff = tp+fp-1
    j = np.searchsorted(diff,0)
    a = diff[j-1] if j else -1
    low = fp[j-1] if j else 0.
    eer = low-a*(fp[j]-low)/(diff[j]-a)
    auc = ((tp-pos*.5)*neg).sum()
    ap = (pos*np.divide(tp,tp+fp,out=np.zeros_like(tp),where=tp+fp>0)).sum()
    return dict(accuracy=acc,balanced_accuracy=acc,precision=precision,recall=recall,
                sensitivity=recall,gar=recall,specificity=1-far,f1=2*recall/(1+recall+far),
                far=far,frr=1-recall,roc_auc=auc,average_precision=ap,eer=eer)


def weights(counts,a,b):
    return counts[a]*np.where(a==b,1,counts[b])


def main():
    if FINAL.exists():
        raise FileExistsError("Final report already sealed")
    score,y,owner,claim = cached()
    check(len(score)==495636 and y.sum()==247818 and np.array_equal(y,owner==claim))
    check(len(np.unique(owner))==25215)
    values,idx = np.unique(-score,return_inverse=True)
    k = int((-values>=T).sum())
    pos = y==1
    pidx,nidx = idx[pos],idx[~pos]
    def compute(w):
        return weighted(np.bincount(pidx,w[pos],len(values)),np.bincount(nidx,w[~pos],len(values)),k)
    point = compute(np.ones(len(y)))
    cm = confusion_matrix(y,score>=T)
    tn,fp,fn,tp = map(int,cm.ravel())
    np.testing.assert_allclose([point["roc_auc"],point["average_precision"],point["far"],point["frr"]],
        [roc_auc_score(y,score),average_precision_score(y,score),fp/(tn+fp),fn/(tp+fn)],atol=1e-10)
    point.update(accuracy=(tp+tn)/len(y),balanced_accuracy=(tp+tn)/len(y),precision=tp/(tp+fp),
        recall=tp/(tp+fn),sensitivity=tp/(tp+fn),gar=tp/(tp+fn),specificity=tn/(tn+fp),
        f1=2*tp/(2*tp+fn+fp),far=fp/(tn+fp),frr=fn/(tp+fn))
    rng = np.random.default_rng(42)
    draws = []
    for _ in trange(1000,desc="Identity bootstrap",mininterval=5):
        counts = np.bincount(rng.integers(25215,size=25215),minlength=25215)
        draws.append(compute(weights(counts,owner,claim)))
        guard()
    ci = {key:np.percentile([d[key] for d in draws],[2.5,97.5]).tolist() for key in point}
    info = read(RUN/"complete.json")
    record = dict(model_sha256=HASH,protocol_sha256=sha(PROTOCOL),threshold=T,
        participants=25215,comparisons=len(y),genuine=tp+fn,impostor=tn+fp,
        matrix=cm.tolist(),tn=tn,fp=fp,fn=fn,tp=tp,metrics=point,ci95=ci,seed=42,replicates=1000,
        peak_bytes=peak(),inference_s=info["inference_s"],scoring_peak_bytes=info["peak_bytes"])
    text = json.dumps(record,indent=2,allow_nan=False)
    with FINAL.open("x") as out:
        out.write(text+"\n")
    print(text)


if __name__=="__main__":
    main()
