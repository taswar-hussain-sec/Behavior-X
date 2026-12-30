"""Lock only a full primary candidate with a validated live path."""
import json
import joblib
import numpy as np
import pyarrow.parquet as pq
from .data import OUT,REPORT,CACHE,folder,load,save,sha,c,check
from ml.inference import verify as inference
from .ablation import projected,ROOT

PRIMARY = ["lr","hist","xgb","forest","lr_ind","xgb7"]
ABLATIONS = ["lr_one","lr_five","lr_matched","lr_drop"]


def rank(record):
    v = record["validation"]
    pts = v["points"]
    return (-round(v["roc_auc"],6),pts["far1"]["frr"],-pts["balanced"]["balanced_accuracy"],
            v["eer"],record["latency_ms"],record["model_bytes"])


def live_check(bundle):
    a = pq.read_table(folder("validation")/"audit"/"0000.parquet").to_pandas().iloc[:128]
    rows = {}
    for path in sorted((ROOT/"manifest").glob("*.parquet")):
        m = pq.read_table(path).to_pandas()
        sub = m[(m.split==1)&m.participant_id.isin(a.claimed)]
        if len(sub):
            rows.update(zip(sub.participant_id,projected("profiles5",path,sub.profile5)))
    profiles = np.stack([rows[i] for i in a.claimed])
    probes = projected("vectors",ROOT/"0000.parquet",a.vector)
    s,decisions = inference.verify(bundle,probes,profiles)
    expected = np.load(CACHE/f"{bundle['name']}_scores.npy")[:len(a)]
    np.testing.assert_allclose(s,expected,rtol=1e-6,atol=1e-7)
    np.testing.assert_array_equal(decisions,expected>=bundle["threshold"])
    single,_ = inference.verify(bundle,probes[0],profiles[0])
    np.testing.assert_allclose(single,s[:1],rtol=1e-6,atol=1e-7)
    return float(np.max(abs(s-expected)))


def select():
    records = {}
    for name in PRIMARY+ABLATIONS:
        r = json.loads((REPORT/f"{name}.json").read_text())
        r["resources"]=json.loads((REPORT/f"fit_{name}_resources.json").read_text())
        check(r["model_hash"]==sha(OUT/f"{name}.joblib"))
        records[name]=r
    winner = min(PRIMARY,key=lambda k:rank(records[k]))
    obj = inference.load(OUT/f"{winner}.joblib")
    obj["metadata"] = records[winner]
    obj["inputs"] = json.loads((REPORT/"inputs.json").read_text())
    obj["preprocessing"] = "training median, log1p, standard scaling" if obj["prep"].linear else "native NaN"
    obj["threshold_rule"] = "validation maximum balanced accuracy, then lower FAR"
    path = OUT/"selected.joblib"
    tmp = path.with_suffix(".tmp")
    joblib.dump(obj,tmp,compress=3)
    tmp.replace(path)
    restored = inference.load(path)
    v,_ = load("validation")
    from .fit import predict
    expected = np.load(CACHE/f"{winner}_scores.npy")
    np.testing.assert_allclose(predict(restored,v),expected,atol=1e-8,rtol=1e-7)
    summary = dict(winner=winner,threshold=float(obj["threshold"]),bundle_sha256=sha(path),
                   bundle_bytes=path.stat().st_size,live_max_error=live_check(restored),
                   candidates=records,primary=PRIMARY,ablations=ABLATIONS)
    save(c.REPORTS/"model_comparison.json",summary)
    print(winner,summary["threshold"],summary["bundle_sha256"])


if __name__=="__main__":
    select()
