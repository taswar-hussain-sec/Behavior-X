import sys
import joblib
import time
import numpy as np
from .data import load,OUT,c,REPORT,save
from .estimators import candidate
from ml.inference.verify import scores

name = sys.argv[1]
x,y = load("train")
indices = np.sort(np.random.default_rng(c.RANDOM_SEED).choice(len(y),120000,replace=False))
x,y = x[indices],y[indices]
prep,model = candidate(name,True)
start = time.perf_counter()
model.fit(prep.fit(x).transform(x),y)
elapsed = time.perf_counter()-start
obj = dict(model=model,prep=prep)
assert np.isfinite(scores(obj,x[:1000])).all()
path = OUT/f"pilot_{name}.joblib"
joblib.dump(obj,path)
r = dict(n=len(x),seconds=elapsed,model_bytes=path.stat().st_size,params={k:("NaN" if isinstance(v,float) and np.isnan(v) else v) for k,v in model.get_params().items()},projected_seconds=elapsed*2313172/len(x))
save(REPORT/f"pilot_{name}.json",r)
print(name,elapsed,r["projected_seconds"],flush=True)
