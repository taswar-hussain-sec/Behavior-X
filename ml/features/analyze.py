"""Streaming training-only moments and enrollment stability diagnostics."""
import os
import warnings
from time import perf_counter
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from .build import p,t,ROOT

OUT = p.c.REPORTS/"feature_analysis"
D = len(t.NAMES)


def analyze():
    start = perf_counter()
    size = (D,D)
    n,s,q,cross = [np.zeros(size) for _ in range(4)]
    bounds = np.full(D,np.inf)
    high = -bounds
    groups = np.zeros((7,D))
    examples = []
    rows = 0
    for path in tqdm(sorted((ROOT/"manifest").glob("*.parquet")),mininterval=10):
        train = pq.read_table(path,columns=["split"])["split"].to_numpy()==0
        a = pq.read_table(ROOT/"attempts"/path.name).to_pandas()
        x = pq.read_table(ROOT/"vectors"/path.name).to_pandas().to_numpy()
        ids = a.vector.to_numpy().reshape(-1,15)[train]
        y = x[ids[ids>=0]]
        rows += len(y)
        examples.append(y[::40])
        mask = np.isfinite(y).astype(float)
        z = np.nan_to_num(y)
        n += mask.T@mask
        s += z.T@mask
        q += (z*z).T@mask
        cross += z.T@z
        bounds = np.minimum(bounds,np.where(mask,y,np.inf).min(0))
        high = np.maximum(high,np.where(mask,y,-np.inf).max(0))
        panel = np.where(ids[:,:,None]>=0,x[ids],np.nan)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",RuntimeWarning)
            avg = np.nanmean(panel,1)
            within = np.nanvar(panel,1)
            valid = np.isfinite(panel).sum(1)>=2
            avg[~valid]=within[~valid]=np.nan
            groups[0] += valid.sum(0)
            groups[1] += np.nansum(avg,0)
            groups[2] += np.nansum(avg**2,0)
            groups[3] += np.nansum(within,0)
            use = a.role5.to_numpy().reshape(-1,15)[train]==1
            enroll = x[ids[use]].reshape(-1,5,D)
            center = np.nanmedian(enroll,1)
            first3 = np.nanmedian(enroll[:,:3],1)
            ok = np.isfinite(enroll[:,0]) & np.isfinite(first3) & np.isfinite(center)
            groups[4] += ok.sum(0)
            for j,other in enumerate([enroll[:,0],first3],5):
                groups[j] += np.where(ok,abs(other-center),0).sum(0)
        p.guard()
    var = q-s*s/n
    corr = (cross-s*s.T/n)/np.sqrt(var*var.T)
    count,sm,sq,within,ne,d1,d3 = groups
    between = np.sqrt(np.maximum(0,sq/count-(sm/count)**2))
    fields = {}
    pairs = []
    for i,name in enumerate(t.NAMES):
        fields[name] = dict(missing=int(rows-n[i,i]),minimum=bounds[i],maximum=high[i],
                            within_rms_sd=np.sqrt(within[i]/count[i]),between_sd=between[i],
                            participants=int(count[i]),stability_n=int(ne[i]),
                            mean_abs_1_to_5=d1[i]/ne[i],mean_abs_3_to_5=d3[i]/ne[i])
        for j in range(i):
            if abs(corr[i,j])>=.95:
                pairs.append([name,t.NAMES[j],corr[i,j]])
    report = dict(training_vectors=rows,features=fields,constant=[t.NAMES[i] for i in np.flatnonzero(bounds==high)],
                  high_correlation=pairs)
    os.environ.setdefault("MPLCONFIGDIR",str(p.c.FEATURES/"plot_cache"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax = plt.subplots(figsize=(16,14),layout="constrained")
    im = ax.imshow(corr,vmin=-1,vmax=1,cmap="RdBu_r")
    ax.set_xticks(range(D),t.NAMES,rotation=90,fontsize=8)
    ax.set_yticks(range(D),t.NAMES,fontsize=8)
    ax.set_title("BEHAVIOR X   /   Training sentences    •    Pairwise Pearson correlation",loc="left",pad=16)
    fig.colorbar(im,ax=ax,shrink=.65)
    fig.savefig(OUT/"correlation.png",dpi=140)
    plt.close(fig)
    sample = np.concatenate(examples)
    for offset in range(0,D,12):
        fig,axes = plt.subplots(4,3,figsize=(13,11),layout="constrained")
        fig.suptitle("Training distributions   /   Every 40th vector per shard   •   Central 99% of observed values",fontsize=15)
        for i,ax in enumerate(axes.flat,offset):
            if i>=D:
                ax.axis("off")
                continue
            v = sample[:,i]
            lo,hi = np.nanpercentile(v,[.5,99.5])
            ax.hist(v[(v>=lo)&(v<=hi)],bins=35,color="#087e83")
            ax.set_title(t.NAMES[i],loc="left")
            ax.spines[["top","right"]].set_visible(False)
        fig.savefig(OUT/f"distributions_{offset//12+1}.png",dpi=130)
        plt.close(fig)
    report.update(seconds=perf_counter()-start,peak_bytes=p.peak())
    p.guard()
    p.write(OUT/"statistics.json",report)
    print(rows,len(pairs),report["constant"],report["seconds"])


if __name__=="__main__":
    analyze()
