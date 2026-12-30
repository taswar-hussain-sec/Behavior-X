"""Descriptive analysis confined to training pairs."""
import os
from time import perf_counter
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from .build import BASE,p,d

OUT = p.c.REPORTS/"comparison_analysis"
ROOT = BASE/"v1"/"train"


def analyze():
    start = perf_counter()
    OUT.mkdir(exist_ok=True)
    size = (d.D,d.D)
    n,s,q,xy = [np.zeros(size) for _ in range(4)]
    lo,hi = np.full(d.D,np.inf),np.full(d.D,-np.inf)
    counts = p.Counter()
    rows = 0
    selected = ["hold_median","iki_median","flight_median","rollover_ratio","keys_per_min"]
    indices = [d.NAMES.index(k) for k in selected]
    samples = [[],[]]
    sums = np.zeros((2,d.D))
    observed = np.zeros_like(sums)
    for path in tqdm(sorted((ROOT/"features").glob("*.parquet")),mininterval=5):
        x = pq.read_table(path).to_pandas().to_numpy()
        a = pq.read_table(ROOT/"audit"/path.name,columns=["label","claimed"]).to_pandas()
        counts.update(a.claimed[a.label==0].tolist())
        rows += len(a)
        valid = np.isfinite(x).astype(float)
        z = np.nan_to_num(x)
        n += valid.T@valid
        s += z.T@valid
        q += (z*z).T@valid
        xy += z.T@z
        lo = np.minimum(lo,np.where(valid,x,np.inf).min(0))
        hi = np.maximum(hi,np.where(valid,x,-np.inf).max(0))
        dist = d.aggregate(x)
        for i in (0,1):
            mask = a.label.to_numpy()==i
            sums[i] += z[mask].sum(0)
            observed[i] += valid[mask].sum(0)
            samples[i].append(np.c_[dist[mask],x[mask][:,indices]])
        p.guard()
    cov = xy-s*s.T/n
    var = q-s*s/n
    corr = cov/np.sqrt(var*var.T)
    pairs = [[d.COLUMNS[i],d.COLUMNS[j],float(corr[i,j])] for i,j in zip(*np.where(np.tril(abs(corr),-1)>=.95))]
    values = [np.concatenate(v) for v in samples]
    labels = ["impostor","genuine"]
    summary = {}
    names = ["median_distance"]+selected
    for j,k in enumerate(names):
        summary[k] = {labels[i]:dict(zip(["p05","p25","median","p75","p95"],np.nanpercentile(v[:,j],[5,25,50,75,95]))) for i,v in enumerate(values)}
    fields = {k:dict(min=lo[j],max=hi[j],missing=int(rows-n[j,j]),missing_pct=100*(rows-n[j,j])/rows,
                     genuine_mean=sums[1,j]/observed[1,j],impostor_mean=sums[0,j]/observed[0,j])
              for j,k in enumerate(d.COLUMNS)}
    os.environ.setdefault("MPLCONFIGDIR",str(p.c.FEATURES/"plot_cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,axes = plt.subplots(2,3,figsize=(14,8),layout="constrained")
    for j,ax in enumerate(axes.flat):
        for i,color in [(1,"#087e83"),(0,"#c04a29")]:
            v = values[i][:,j]
            v = np.sort(v[np.isfinite(v)])
            idx = np.linspace(0,len(v)-1,1500).astype(int)
            ax.plot(v[idx],(idx+1)/len(v),color=color,label=labels[i],lw=2)
        ax.set_xscale("symlog",linthresh=.5)
        ax.set_title(names[j].replace("_"," ").capitalize(),loc="left")
        ax.set_ylim(0,1.02)
        ax.grid(alpha=.18)
        ax.spines[["top","right"]].set_visible(False)
    axes[0,0].legend(frameon=False)
    fig.suptitle("BEHAVIOR X    /    Training comparisons    •    Cumulative share by normalized distance")
    fig.supxlabel("Absolute normalized difference    ·    linear near zero, logarithmic above 0.5")
    fig.savefig(OUT/"distributions.png",dpi=150)
    plt.close(fig)
    fig,ax = plt.subplots(figsize=(15,13),layout="constrained")
    im = ax.imshow(corr,cmap="RdBu_r",vmin=-1,vmax=1)
    ax.set_xticks(range(d.D),d.NAMES,rotation=90,fontsize=8)
    ax.set_yticks(range(d.D),d.NAMES,fontsize=8)
    ax.set_title("BEHAVIOR X   /   Training comparisons   •   Pearson correlation of normalized differences")
    fig.colorbar(im,ax=ax,shrink=.65)
    fig.savefig(OUT/"correlations.png",dpi=140)
    plt.close(fig)
    p.guard()
    result = dict(rows=rows,dimensions=d.D,profiles=dict(p.Counter(counts.values())),fields=fields,
                  constants=[d.COLUMNS[j] for j in np.flatnonzero(lo==hi)],high_correlation=pairs,
                  distributions=summary,seconds=perf_counter()-start,peak_bytes=p.peak())
    p.write(OUT/"statistics.json",result)
    print(rows,summary["median_distance"],len(pairs),result["constants"])


if __name__=="__main__":
    analyze()
