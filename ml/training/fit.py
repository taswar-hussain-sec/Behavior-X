"""One reproducible candidate per process."""
import gc
import sys
import time
import json
import warnings
import platform
from importlib.metadata import version
import joblib
import numpy as np
from .data import load,save,sha,check,REPORT,CACHE,OUT,SOURCE,COLUMNS,c
from .estimators import candidate
from .metrics import evaluate
from ml.inference.verify import scores

clock = time.perf_counter


def predict(obj,x):
    return np.concatenate([scores(obj,x[i:i+20000]) for i in range(0,len(x),20000)])


def latency(obj,x,n):
    scores(obj,x[:n])
    times = []
    for i in range(25):
        start = clock()
        scores(obj,x[i:i+n])
        times.append((clock()-start)*1000)
    return float(np.median(times))


def train(name):
    variant = {"lr_one":"one","lr_five":"five","lr_matched":"matched"}.get(name,"main")
    x,y = load("train",variant)
    v,w = load("validation",variant)
    meta = REPORT/("inputs.json" if variant=="main" else "ablation_inputs.json")
    hashes = json.loads(meta.read_text())
    for split in ("train","validation"):
        expected = hashes[split]["cache"] if variant=="main" else hashes[split][variant]
        check([sha(CACHE/f"{variant}_{split}{k}.npy") for k in "Xy"]==expected)
    prep,model = candidate(name)
    schema = json.loads((SOURCE/"schema.json").read_text())
    check(schema["columns"]==COLUMNS)
    print("Fitting",name,x.shape,v.shape,flush=True)
    start = clock()
    with warnings.catch_warnings(record=True) as issues:
        warnings.simplefilter("always")
        prep.fit(x)
        if prep.linear:
            z = np.empty((len(x),len(prep.keep)+len(prep.ind)),dtype=np.float32)
            for i in range(0,len(x),10000):
                z[i:i+10000] = prep.transform(x[i:i+10000])
            model.fit(z,y)
            del z
        elif name.startswith("xgb"):
            model.fit(x,y,eval_set=[(v,w)],verbose=40)
        else:
            model.fit(x,y)
    fit_s = clock()-start
    gc.collect()
    versions = {k:version(k) for k in "numpy scipy scikit-learn xgboost pyarrow joblib polars matplotlib seaborn psutil".split()}
    versions["python"]=platform.python_version()
    params = {k:("NaN" if isinstance(val,float) and np.isnan(val) else val) for k,val in model.get_params().items()}
    obj = dict(name=name,model=model,prep=prep,columns=COLUMNS,floors=schema["floors"],versions=versions,
               representation="robust_v1" if variant in ("main","matched") else "absolute",
               enrollment="timing_v1_one" if variant=="one" else "timing_v1_five")
    start = clock()
    pred = predict(obj,v)
    validation = evaluate(w,pred)
    val_s = clock()-start
    threshold = validation["points"]["balanced"]["threshold"]
    training = evaluate(y,predict(obj,x),threshold)
    record = dict(name=name,variant=variant,params=params,versions=versions,seed=c.RANDOM_SEED,
                  input_hash=sha(meta),schema_hash=sha(SOURCE/"schema.json"),training=training,validation=validation,
                  fit_s=fit_s,validation_s=val_s,latency_ms=latency(obj,v,1),batch1024_ms=latency(obj,v,1024),
                  warnings=[str(z.message) for z in issues],dimensions=model.n_features_in_,
                  iterations=int(np.max(model.n_iter_)) if hasattr(model,"n_iter_") else None,
                  indicator_indices=list(map(int,prep.ind)) if prep.linear else [],
                  best_iteration=int(model.best_iteration) if name.startswith("xgb") else None)
    if name.startswith("xgb"):
        record["rounds"]=len(model.evals_result()["validation_0"]["auc"])
    obj.update(threshold=threshold,metadata=record)
    dest = OUT/f"{name}.joblib"
    tmp = dest.with_suffix(".tmp")
    joblib.dump(obj,tmp,compress=3)
    tmp.replace(dest)
    loaded = joblib.load(dest)
    replay = predict(loaded,v)
    np.testing.assert_allclose(pred,replay,rtol=1e-7,atol=1e-8)
    record.update(model_bytes=dest.stat().st_size,model_hash=sha(dest),reload_max_error=float(np.max(abs(pred-replay))))
    np.save(CACHE/f"{name}_scores.npy",pred)
    save(REPORT/f"{name}.json",record)
    print(name,"fit",fit_s,"AUC",validation["roc_auc"],"threshold",threshold,"warnings",record["warnings"],flush=True)


if __name__=="__main__":
    train(sys.argv[1])
