"""One-shot final assessment. No training or threshold search."""
from time import perf_counter
import json
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from ml.training.data import c,OUT,SOURCE,REPORT,sha,check,allow,save
from ml.inference.verify import load,scores
from ml.preprocessing.inspect_dataset import guard,peak

MODEL = OUT/"selected.joblib"
HASH = "b72ae13cf81e1aefe06ce5d80bd1bc56a891e4f15f6bde02785565bdbb6923df"
T = 0.5107298493385315
RUN = c.DATA/"final_v1"
DEST = c.REPORTS/"evaluation"
FINAL = c.REPORTS/"final_metrics.json"
PROTOCOL = c.ROOT/"docs/FINAL_PROTOCOL.md"
TEST = SOURCE/"test"
FEATURES = c.FEATURES/"timing_v1"


def read(path):
    return json.loads(path.read_text())


def artifacts():
    files = [*OUT.glob("*.joblib"),*REPORT.glob("*.json"),c.REPORTS/"model_comparison.json",
             *c.ROOT.glob("ml/training/*.py"),*c.ROOT.glob("ml/inference/*.py"),PROTOCOL,
             *c.DATA.glob("training_v1/*.npy")]
    return {str(f.relative_to(c.ROOT)):sha(f) for f in sorted(files)}


def frozen():
    r = read(c.REPORTS/"model_comparison.json")
    check(sha(MODEL)==HASH==r["bundle_sha256"])
    b = load(MODEL)
    check(r["winner"]==b["name"]=="xgb7" and r["threshold"]==b["threshold"]==T)
    check(b["enrollment"]=="timing_v1_five" and b["representation"]=="robust_v1")
    check(b["model"].get_params()["max_depth"]==7 and b["model"].best_iteration==159)
    check(b["model"].n_features_in_==58 and list(b["model"].classes_)==[0,1])
    check(not b["prep"].linear and b["prep"].keep==list(range(58)))
    allow(b["columns"])
    schema = read(SOURCE/"schema.json")
    check(sha(SOURCE/"schema.json")==b["metadata"]["schema_hash"]==read(REPORT/"xgb7.json")["schema_hash"])
    check(schema["columns"]==b["columns"] and schema["floors"]==b["floors"])
    check(np.all(np.isfinite(b["floors"])) and min(b["floors"])>0)
    return b


def preflight():
    b = frozen()
    groups = [set(),set(),set()]
    expected = [set(),set(),set()]
    hashes = []
    count = 0
    for kind in ("audit","features"):
        check(len(list((TEST/kind).glob("*.parquet")))==169)
    for i in tqdm(range(169),desc="Integrity",mininterval=5):
        name = f"{i:04}.parquet"
        cp = read(TEST/f"{i:04}.json")
        for k in ("features","audit"):
            check(sha(TEST/k/name)==cp[k])
            hashes.append(cp[k])
        tab = pq.read_table(TEST/"features"/name)
        allow(tab.column_names)
        x = tab.to_pandas().to_numpy()
        check(not np.isinf(x).any() and np.nanmin(x)>=0 and int(np.isnan(x).sum())==cp["nulls"])
        a = pq.read_table(TEST/"audit"/name).to_pandas()
        check(len(a)==len(tab) and np.array_equal(a.label,a.actual==a.claimed))
        check(np.array_equal(a.comparison_id,3*10**9+count+np.arange(len(a))))
        count += len(a)
        cp4 = read(FEATURES/f"{i:04}.json")["outputs"]
        for k in ("manifest","attempts","probes5"):
            check(sha(FEATURES/k/name)==cp4[k])
        m = pq.read_table(FEATURES/"manifest"/name).to_pandas()
        attempts = pq.read_table(FEATURES/"attempts"/name).to_pandas()
        for j in range(3):
            expected[j].update(m.participant_id[(m.split==j)& (m.status5==0)])
        ids = set(m.participant_id[(m.split==2)&(m.status5==0)])
        selected = attempts[attempts.participant_id.isin(ids)]
        en = selected[selected.role5==1]
        probes = selected[selected.role5==2]
        check(set(en.participant_id)==ids and (en.groupby("participant_id").size()==5).all())
        check(not selected.duplicated(["participant_id","section"]).any())
        check(not np.intersect1d(en.vector,probes.vector).size)
        check(np.array_equal(attempts.participant_id.to_numpy()[a.attempt],a.actual))
        check(np.array_equal(attempts.vector.to_numpy()[a.attempt],a.vector))
        for label in (0,1):
            check(np.array_equal(np.sort(a.attempt[a.label==label]),probes.index))
        for split,k in enumerate(["train","validation","test"]):
            if split<2:
                check(sha(SOURCE/k/"audit"/name)==b["inputs"][k]["hashes"]["audit/"+name])
            meta = pq.read_table(SOURCE/k/"audit"/name,columns=["actual","claimed"])
            groups[split].update(meta["actual"].to_numpy())
            groups[split].update(meta["claimed"].to_numpy())
        guard()
    check(groups==expected)
    check(count==495636 and list(map(len,groups))==[117617,25203,25215])
    check(len(set.union(*groups))==sum(map(len,groups)))
    return b,hashes,np.array(sorted(groups[2]))


def reserve(run,final):
    if run.exists() or final.exists():
        raise FileExistsError("Final run already reserved. Use saved scores only.")
    run.mkdir(exist_ok=False)


def main():
    if RUN.exists() or FINAL.exists():
        raise FileExistsError("Final run already reserved")
    before = artifacts()
    b,hashes,ids = preflight()
    print("Integrity passed before scoring",flush=True)
    reserve(RUN,FINAL)
    DEST.mkdir(exist_ok=True)
    save(RUN/"before.json",before)
    save(RUN/"hashes.json",hashes)
    start = perf_counter()
    elapsed = 0.
    parts = []
    for i in tqdm(range(169),desc="Frozen inference"):
        name = f"{i:04}.parquet"
        check(sha(TEST/"features"/name)==hashes[2*i] and sha(TEST/"audit"/name)==hashes[2*i+1])
        a = pq.read_table(TEST/"audit"/name,columns=["actual","claimed","label"]).to_pandas()
        x = pq.read_table(TEST/"features"/name).to_pandas().to_numpy()
        begin = perf_counter()
        pred = scores(b,x)
        elapsed += perf_counter()-begin
        check(np.isfinite(pred).all() and len(pred)==len(a))
        part = dict(score=pred,label=a.label.to_numpy(),owner=np.searchsorted(ids,a.actual).astype("int32"),
                    claim=np.searchsorted(ids,a.claimed).astype("int32"))
        np.savez(RUN/f"{i:04}.npz",**part)
        parts.append(sha(RUN/f"{i:04}.npz"))
        guard()
    check(artifacts()==before)
    save(RUN/"complete.json",dict(hashes=parts,model=HASH,protocol=sha(PROTOCOL),rows=495636,
        elapsed_s=perf_counter()-start,inference_s=elapsed,peak_bytes=peak()))
    print("Sealed 169 prediction shards",flush=True)


def cached():
    info = read(RUN/"complete.json")
    check(info["model"]==sha(MODEL)==HASH and info["protocol"]==sha(PROTOCOL))
    check(len(info["hashes"])==169)
    rows = []
    for i,h in enumerate(info["hashes"]):
        f = RUN/f"{i:04}.npz"
        check(sha(f)==h)
        with np.load(f) as z:
            rows.append([z[k] for k in ("score","label","owner","claim")])
    return [np.concatenate(col) for col in zip(*rows)]


if __name__=="__main__":
    main()
