"""Pure timing features. One row per complete, ordered attempt, NaN padded."""
import numpy as np

PAUSE = 500
MIN_KEYS = 11
CONTRACT = {}


def divide(a,b):
    return np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b>0)


def quant(x, q):
    # Ascending with padding at the right. Linear order-statistic interpolation.
    ordered = np.sort(x,axis=1)
    n = np.maximum(0,np.isfinite(x).sum(1)-1)
    out = []
    for p in q:
        i = n*p
        low = i.astype(int)
        r = np.arange(len(x))
        a = ordered[r,low]
        out.append(a+(ordered[r,np.minimum(low+1,n)]-a)*(i-low))
    return out


def runs(mask):
    """Lengths at the last True in each maximal run."""
    index = np.arange(mask.shape[1])+1
    length = index-np.maximum.accumulate(np.where(mask,0,index),axis=1)
    return np.where(mask & ~np.c_[mask[:,1:],np.zeros(len(mask),bool)],length,np.nan)


def extract(down,up):
    features = {}

    def add(name,x,formula,unit="ms",bounds=">= 0",missing="empty subset"):
        if np.isinf(x).any():
            raise ValueError("Infinite feature")
        features[name] = x
        CONTRACT[name] = [formula,unit,bounds,missing]

    def stats(prefix,x,label,full=False,signed=False,subset=("mean","median","max")):
        count = np.isfinite(x).sum(1)
        mean = divide(np.nansum(x,axis=1),count)
        std = np.sqrt(divide(np.nansum((x-mean[:,None])**2,axis=1),count))
        if full:
            lo,p10,p25,med,p75,p90,hi = quant(x,[0,.1,.25,.5,.75,.9,1])
            mad, = quant(abs(x-med[:,None]),[.5])
            values = dict(mean=mean,median=med,std=std,min=lo,max=hi,p10=p10,p25=p25,p75=p75,p90=p90,iqr=p75-p25,mad=mad)
        else:
            med,hi = quant(x,[.5,1])
            values = {k:v for k,v in dict(mean=mean,median=med,max=hi,std=std).items() if k in subset}
        for k,v in values.items():
            bounds = "real" if signed and k not in ("std","iqr","mad") else ">= 0"
            add(prefix+"_"+k,v,f"{k} of {label}","ms",bounds)
        if full and not signed:
            add(prefix+"_cv",divide(std,mean),f"std / mean of {label}","ratio",missing="zero mean")
            add(prefix+"_rmad",divide(mad,med),f"MAD / median of {label}","ratio",missing="zero median")

    hold = up-down
    iki = np.diff(down,axis=1)
    flight = down[:,1:]-up[:,:-1]
    n = np.isfinite(hold).sum(1)
    if (n<MIN_KEYS).any() or (hold<0).any() or (iki<0).any():
        raise ValueError("Invalid attempt")
    stats("hold",hold,"H",True)
    stats("iki",iki,"I",True)
    stats("flight",flight,"F",True,True)
    stats("positive",np.where(flight>0,flight,np.nan),"F where F > 0")
    stats("overlap",np.where(flight<0,-flight,np.nan),"−F where F < 0")
    add("rollover_ratio",(flight<0).sum(1)/(n-1),"count(F < 0) / (N − 1)","ratio","[0,1]","never")
    run = runs(flight<0)
    add("rollover_run_max",np.max(np.nan_to_num(run),1),"longest consecutive F < 0 run, zero when absent","transitions",missing="never")
    add("keys_per_min",divide(60000*n,np.nanmax(up,1)-down[:,0]),"60000 N / (latest release − first press)","keys/min",missing="zero duration")
    speed = divide(np.full_like(iki,60000),iki)
    add("local_speed_median",quant(speed,[.5])[0],"median S","keys/min",missing="no positive intervals")
    valid = np.isfinite(speed).sum(1)
    avg = divide(np.nansum(speed,1),valid)
    add("local_speed_std",np.sqrt(divide(np.nansum((speed-avg[:,None])**2,1),valid)),"std S","keys/min",missing="no positive intervals")
    add("speed_change",quant(abs(np.diff(speed,axis=1))/speed[:,:-1],[.5])[0],"median absolute successive S change / preceding S (ratio per step)","ratio",missing="no adjacent positive intervals")
    add("iki_rmssd",np.sqrt(np.nanmean(np.diff(iki,axis=1)**2,1)),"root mean square successive difference of I")
    add("pause_ratio",(iki>=PAUSE).sum(1)/(n-1),"count(I ≥ 500) / (N − 1)","ratio","[0,1]","never")
    stats("pause",np.where(iki>=PAUSE,iki,np.nan),"I ≥ 500")
    burst = np.where(iki<PAUSE,iki,np.nan)
    stats("within_burst",burst,"I < 500",subset=("median","std"))
    # A pause ends the current burst, including singleton bursts.
    idx = np.arange(hold.shape[1])
    starts = np.maximum.accumulate(np.where(np.c_[np.ones(len(n),bool),iki>=PAUSE],idx,0),1)
    ends = (idx==n[:,None]-1) | np.c_[iki>=PAUSE,np.zeros(len(n),bool)]
    lengths = np.where(ends,idx-starts+1,np.nan)
    add("burst_median",quant(lengths,[.5])[0],"median burst length","keys",">= 1","never")
    add("burst_std",np.nanstd(lengths,axis=1),"std burst length","keys",missing="never")
    return np.column_stack(list(features.values()))


def live(down,up,gap=False):
    """One browser attempt, already matched, in stable press order."""
    d,u = np.asarray(down,float),np.asarray(up,float)
    if gap or d.ndim!=1 or d.shape!=u.shape or not np.isfinite([d,u]).all():
        raise ValueError("Incomplete attempt")
    return extract(d[None,:],u[None,:])[0]


live(np.arange(MIN_KEYS),np.arange(MIN_KEYS)+1)
NAMES = list(CONTRACT)
