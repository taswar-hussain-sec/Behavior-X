"""Check the inference contract without loading any project data matrices."""
import sys
from time import perf_counter
import numpy as np
from ml.inference.verify import load,verify
from ml.features.timing import live,NAMES
from .final import MODEL,HASH,T,sha,check,peak,DEST,save,c


def ordered_verify(bundle,x,m,columns):
    check(list(columns)==NAMES,"Mismatched timing order")
    check(np.ndim(x) in (1,2) and np.shape(x)[-1]==58,"Bad input shape")
    return verify(bundle,x,m)


def fixtures():
    times = np.arange(24)*135
    vectors = np.stack([live(times,times+85+i) for i in range(6)])
    center = np.median(vectors[:5],0)
    return vectors[5],np.r_[center,np.median(abs(vectors[:5]-center),0)]


def main():
    def block(event,args):
        if event=="open" and str(args[0]).startswith(str(c.DATA)+"/"):
            raise PermissionError("Dataset I/O disabled")
    sys.addaudithook(block)
    check(sha(MODEL)==HASH)
    start = perf_counter()
    b = load(MODEL)
    loading = perf_counter()-start
    x,m = fixtures()
    baseline = ordered_verify(b,x,m,NAMES)
    check(np.isnan(x).any() and np.isfinite(baseline[0]).all())
    times = {}
    for size in (1,1024):
        xs,ms = np.tile(x,(size,1)),np.tile(m,(size,1))
        runs = []
        for _ in range(50):
            start = perf_counter()
            pred,decision = ordered_verify(b,xs,ms,NAMES)
            runs.append((perf_counter()-start)*1000)
        np.testing.assert_allclose(pred,baseline[0][0])
        np.testing.assert_array_equal(decision,pred>=T)
        times[size]=np.percentile(runs,[50,95]).tolist()
    np.testing.assert_array_equal(verify(load(MODEL),x,m)[0],baseline[0])
    r = dict(first_load_s=loading,latency_ms_median_p95=times,peak_bytes=peak(),dataset_blocked=True)
    save(DEST/"interface.json",r)
    print(r)


if __name__=="__main__":
    main()
