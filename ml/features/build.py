"""Versioned timing vectors and role indexes. No pair construction."""
import sys
from . import enrollment
from pathlib import Path
from time import perf_counter
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from tqdm import tqdm
from ml.preprocessing import preprocess_dataset as p
from . import timing as t

ROOT = p.c.FEATURES/"timing_v1"
PILOT = p.c.FEATURES/"pilot_v1"
RECOVERY = p.c.FEATURES/"recovery_v1"
KINDS = ["vectors","attempts","profiles1","profiles5","probes1","probes5","manifest"]
PROFILE = ["center_"+k for k in t.NAMES]+["mad_"+k for k in t.NAMES]


def matrix(x,names):
    return pa.table({name:pa.array(v,mask=np.isnan(v)) for name,v in zip(names,x.T,strict=True)})


def source_files():
    files = sorted(p.ROOT.glob("events-*.parquet"))
    if len(files)!=169:
        raise ValueError("Phase 3 inventory")
    return files


def read(path,part):
    tab = pq.read_table(path,columns=["participant_id","sentence_order","test_section_id","press_time","release_time","original_event_order","flags","role"])
    uid,rank,sid,d,u,pos,flags,role = [col.to_numpy() for col in tab.columns]
    idx = np.flatnonzero(np.r_[True,(uid[1:]!=uid[:-1])|(rank[1:]!=rank[:-1])])
    n = np.diff(np.r_[idx,len(uid)])
    bits = np.bitwise_or.reduceat(flags,idx)
    end = np.maximum.reduceat(u,idx)
    if not np.array_equal(rank[idx].reshape(-1,15),np.broadcast_to(np.arange(1,16),(len(idx)//15,15))):
        raise ValueError("Unexpected Phase 3 ordering")
    prior = np.maximum.accumulate(end.reshape(-1,15),axis=1)
    ambiguous = d[idx]<=np.c_[np.full(len(prior),-1),prior[:,:-1]].ravel()
    gap = np.r_[False,pos[1:]!=pos[:-1]+1]
    gap[idx] = False
    broken = np.logical_or.reduceat(gap,idx) | ((bits & (128|256))!=0)
    reason = np.select([broken,ambiguous,n<t.MIN_KEYS],[1,2,3],0).astype("int8")
    choose = np.isin(uid[idx],part.participant_id)
    starts = idx[choose]
    attempts = dict(participant_id=uid[starts],section=sid[starts],rank=rank[starts],
                    original_role=role[starts],reason=reason[choose],keys=n[choose])
    if not np.array_equal(uid[starts],np.repeat(part.participant_id.to_numpy(),15)):
        raise ValueError("Ownership mismatch")
    return attempts,d,u,starts


def vectors(a,d,u,starts):
    good = a["reason"]==0
    starts,n = starts[good],a["keys"][good]
    x = np.empty((len(n),len(t.NAMES)))
    # Bucket by length to bound padding.
    order = np.argsort(n,kind="stable")
    for i in range(0,len(order),1024):
        ids = order[i:i+1024]
        cols = np.arange(n[ids].max())
        mask = cols<n[ids,None]
        take = starts[ids,None]+np.where(mask,cols,0)
        x[ids] = t.extract(np.where(mask,d[take]-d[starts[ids],None],np.nan),
                           np.where(mask,u[take]-d[starts[ids],None],np.nan))
        p.guard()
    return x


def protocol(a,x,part):
    good = a["reason"]==0
    ref = np.where(good,np.cumsum(good)-1,-1)
    a["vector"] = ref
    valid = good.reshape(-1,15)
    count = valid.sum(1)
    manifest = dict(participant_id=part.participant_id.to_numpy(),split=part.split.to_numpy(),usable=count)
    tables = {"vectors":matrix(x,t.NAMES)}
    for k in (1,5):
        status = np.where(count<k+1,1,0)
        if k==1:
            status[~valid[:,0]] = 2
        active = status==0
        ranks = np.cumsum(valid,1)
        enrollment_mask = valid & active[:,None] & (ranks<=k)
        probes = valid & active[:,None] & (ranks>k)
        a[f"role{k}"] = (enrollment_mask+2*probes).astype("int8").ravel()
        manifest[f"status{k}"] = status
        manifest[f"profile{k}"] = np.where(active,active.cumsum()-1,-1)
        samples = x[ref[enrollment_mask.ravel()]].reshape(-1,k,len(t.NAMES))
        if k==5:
            tables["profiles5"] = matrix(enrollment.aggregate(samples),PROFILE)
        else:
            tables["profiles1"] = matrix(samples[:,0,:],t.NAMES)
        tables[f"probes{k}"] = pa.table({"attempt":np.flatnonzero(probes.ravel()),"vector":ref[probes.ravel()]})
    tables["manifest"] = pa.table(manifest)
    tables["attempts"] = pa.table(a)
    return tables


def stamp():
    paths = [Path(__file__),Path(t.__file__),Path(enrollment.__file__),Path(p.c.__file__),p.ROOT/"run.json",p.ROOT/"manifest.parquet"]
    return p.checksum([p.digest(i) for i in paths]+[np.__version__,pa.__version__,sys.version])


def build(mode):
    source_files_cached = source_files()
    start = perf_counter()
    root = {"full":ROOT,"pilot":PILOT,"interrupt":RECOVERY,"resume":RECOVERY}[mode]
    root.mkdir(parents=True,exist_ok=True)
    for name in KINDS:
        (root/name).mkdir(exist_ok=True)
    config = stamp()
    meta = root/"schema.json"
    schema = dict(config=config,features=t.CONTRACT,order=t.NAMES,profile5=PROFILE)
    if meta.exists() and p.json.loads(meta.read_text())!=schema:
        raise ValueError("Incompatible feature run")
    p.write(meta,schema)
    manifest = pq.read_table(p.ROOT/"manifest.parquet").to_pandas()
    if mode!="full":
        manifest = manifest[manifest.split==0].iloc[:2000]
    totals = p.Counter()
    hashes = []
    with tqdm(total=len(manifest),unit="people",mininterval=10) as bar:
        for i,part in manifest.groupby("shard"):
            path = source_files_cached[i]
            sha = p.digest(path)
            if sha!=p.json.loads(path.with_suffix(".json").read_text())["sha"]:
                raise ValueError("Phase 3 hash mismatch")
            paths = {k:root/k/f"{i:04}.parquet" for k in KINDS}
            cp = root/f"{i:04}.json"
            if cp.exists():
                entry = p.json.loads(cp.read_text())
                if (entry["source"]!=sha or entry["config"]!=config or
                    entry["outputs"]!={k:p.digest(f) for k,f in paths.items()}):
                    raise ValueError("Checkpoint mismatch")
            else:
                a,d,u,starts = read(path,part)
                x = vectors(a,d,u,starts)
                tables = protocol(a,x,part)
                counts = {k:len(v) for k,v in tables.items()}
                for j in (1,2,3):
                    counts[f"reason{j}"] = int((a["reason"]==j).sum())
                for k in (1,5):
                    for j in (1,2):
                        counts[f"excluded{k}_{j}"] = int((tables["manifest"][f"status{k}"].to_numpy()==j).sum())
                counts["nulls"] = int(np.isnan(x).sum())
                for k,f in paths.items():
                    tmp = f.with_suffix(".partial")
                    pq.write_table(tables[k],tmp,compression="zstd",use_dictionary=False)
                    tmp.replace(f)
                entry = dict(config=config,source=sha,counts=counts,outputs={k:p.digest(f) for k,f in paths.items()})
                p.write(cp,entry)
            hashes.append(sha)
            totals.update(entry["counts"])
            bar.update(len(part))
            bar.set_postfix_str(p.monitor(),refresh=False)
            if mode=="interrupt":
                raise InterruptedError("Committed first pilot shard")
    seconds = perf_counter()-start
    size = sum(f.stat().st_size for f in root.glob("*/*.parquet"))
    report = dict(config=config,source=p.checksum(hashes),counts=dict(totals),features=len(t.NAMES),
                  seconds=seconds,peak_bytes=p.peak(),bytes=size,shards=len(hashes),
                  attempts_s=totals["attempts"]/seconds,people_s=len(manifest)/seconds,
                  projected_seconds=seconds*168593/len(manifest),projected_bytes=size*168593//len(manifest))
    p.write(p.c.REPORTS/"feature_summary.json" if mode=="full" else root/"summary.json",report)
    print(report)


if __name__=="__main__":
    build(sys.argv[1])
