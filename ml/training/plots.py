"""Training resources and validation-only diagnostic plots."""
import os
import json
import numpy as np
from sklearn.metrics import roc_curve,precision_recall_curve,roc_auc_score,confusion_matrix
from .data import c,CACHE,load,OUT,save,check,COLUMNS
from ml.inference.verify import load as restore,scores

os.environ.setdefault("MPLCONFIGDIR",str(CACHE/"mpl"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DEST = c.REPORTS/"validation"
COLORS = ["#136f77","#ab4b25","#425eb0","#965383","#758b21","#233548"]
LABELS = ["Logistic","HistGB","XGB 5","Forest","LR + flags","XGB 7"]


def export(fig,name,title):
    fig.suptitle("BEHAVIOR X    /    VALIDATION     •     "+title,fontsize=15,weight="bold",color="#18384c")
    fig.savefig(DEST/(name+".png"),dpi=190,bbox_inches="tight")
    plt.close(fig)


def charts():
    plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"font.size":10})
    r = json.loads((c.REPORTS/"model_comparison.json").read_text())
    records = r["candidates"]
    names = r["primary"]
    x,y = load("validation")
    for title,key,fn,unit in [
        ("Candidate ranking","comparison",lambda v:v["validation"]["roc_auc"],"ROC-AUC"),
        ("Fit time including transformations","fit_time",lambda v:v["fit_s"],"Seconds"),
        ("Candidate artifact size","model_size",lambda v:v["model_bytes"]/1024,"KiB")]:
        fig,ax = plt.subplots(figsize=(10,5),layout="constrained")
        z = [fn(records[k]) for k in names]
        bars = ax.barh(LABELS,z,color=COLORS,height=.65)
        ax.bar_label(bars,fmt="%.5f" if key=="comparison" else "%.2f",padding=6)
        ax.set_xlim(0,max(z)*1.17)
        ax.set_xlabel(unit)
        export(fig,key,title)
    fig,axes = plt.subplots(2,3,figsize=(13,8),layout="constrained")
    for name,ax,label in zip(names,axes.flat,LABELS):
        p = records[name]["validation"]["points"]["balanced"]
        cm = np.array(p["matrix"])
        pred = np.load(CACHE/f"{name}_scores.npy")
        np.testing.assert_array_equal(cm,confusion_matrix(y,pred>=p["threshold"]))
        np.testing.assert_allclose(roc_auc_score(y,pred),records[name]["validation"]["roc_auc"])
        ax.imshow(cm,cmap="Blues",vmin=0,vmax=248008)
        for (i,j),value in np.ndenumerate(cm):
            ax.text(j,i,f"{value:,}",ha="center",va="center",fontsize=14,color="white" if value>120000 else "#152939")
        for f in (ax.set_xticks,ax.set_yticks):
            f([0,1],["Impostor","Genuine"])
        ax.set(xlabel="Predicted",ylabel="Actual",title=label)
    export(fig,"confusion","Balanced operating points")
    for kind in ["roc","pr","errors","scores"]:
        grid = kind in ("errors","scores")
        fig,axes = plt.subplots(2 if grid else 1,3 if grid else 1,figsize=(14,8) if grid else (9,6),layout="constrained",squeeze=False)
        for i,name in enumerate(names):
            ax = axes.flat[i if grid else 0]
            pred = np.load(CACHE/f"{name}_scores.npy")
            ax.grid(alpha=.15)
            if kind=="scores":
                for j,label in enumerate(["Impostor","Genuine"]):
                    ax.hist(pred[y==j],bins=50,range=(0,1),density=True,color=COLORS[1-j],label=label,alpha=.68)
                ax.set(xlabel="Match score",ylabel="Density")
            elif kind=="errors":
                f,t,h = roc_curve(y,pred,drop_intermediate=False)
                ax.plot(h[1:],f[1:],label="FAR",color=COLORS[1])
                ax.plot(h[1:],1-t[1:],label="FRR",color=COLORS[0])
                ax.set(xlabel="Acceptance threshold",ylabel="Error rate")
            else:
                if kind=="roc":
                    a,b,_ = roc_curve(y,pred)
                    ax.set(xlabel="False acceptance rate",ylabel="Genuine acceptance rate")
                else:
                    b,a,_ = precision_recall_curve(y,pred)
                    ax.set(xlabel="Recall",ylabel="Precision")
                ax.plot(a,b,label=LABELS[i],color=COLORS[i],lw=1.8)
            if grid:
                ax.axvline(records[name]["validation"]["points"]["balanced"]["threshold"],ls="--",color="#27344a")
                ax.set_title(LABELS[i])
            ax.legend(frameon=False)
        export(fig,kind,dict(roc="ROC curves",pr="Precision–recall curves",errors="FAR and FRR by threshold",scores="Match score distributions")[kind])
    obj = restore(OUT/"selected.joblib")
    rng = np.random.default_rng(c.RANDOM_SEED)
    ix = rng.choice(len(x),20000,replace=False)
    sample = x[ix].copy()
    baseline = roc_auc_score(y[ix],scores(obj,sample))
    importance = {}
    for j,k in enumerate(COLUMNS):
        original = sample[:,j].copy()
        values = []
        for _ in range(3):
            sample[:,j] = rng.permutation(original)
            values.append(baseline-roc_auc_score(y[ix],scores(obj,sample)))
        importance[k]=float(np.mean(values))
        sample[:,j] = original
    save(DEST/"importance.json",dict(model=r["winner"],seed=42,n=20000,repeats=3,mean_auc_drop=importance))
    keys = sorted(importance,key=importance.get)[-12:]
    fig,ax = plt.subplots(figsize=(11,6),layout="constrained")
    ax.barh(keys,[importance[k] for k in keys],color=COLORS[0])
    ax.set_xlabel("Mean ROC-AUC decrease after permutation   /   20,000 rows, three repeats")
    export(fig,"importance","Selected model · permutation importance")
    print([(k,importance[k]) for k in keys[::-1][:6]])


if __name__=="__main__":
    charts()
