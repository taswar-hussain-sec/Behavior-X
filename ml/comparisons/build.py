"""Bounded comparison writer. Shards correspond to Phase 4 sources."""
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from tqdm import tqdm
from ml.features import build as b
from ml.preprocessing import preprocess_dataset as p
from . import distance as d

BASE = p.c.DATA/"comparisons"
PARTS = ("train","validation","test")
SEED = p.c.RANDOM_SEED
LIMIT = p.c.COMPARISON_BATCH_SIZE
FILES = sorted((b.ROOT/"manifest").glob("*.parquet"))


def require(condition):
    if not condition:
        raise ValueError("Comparison invariant or checkpoint mismatch")


def source(files):
    hashes = []
    for path in files:
        cp = p.json.loads((b.ROOT/path.with_suffix(".json").name).read_text())
        for k in b.KINDS:
            sha = p.digest(b.ROOT/k/path.name)
            require(sha==cp["outputs"][k])
            hashes.append(sha)
    return p.checksum(hashes+[p.digest(b.ROOT/"schema.json")])


def deck(owner,n,partition):
    """Random balanced claims. Repair self matches by capacity-preserving swaps."""
    if n<2:
        raise ValueError("Need two profiles")
    rng = np.random.default_rng([SEED,partition])
    claim = rng.permutation(n)[np.arange(len(owner))%n]
    rng.shuffle(claim)
    for i in np.flatnonzero(claim==owner):
        if claim[i]!=owner[i]:
            continue
        candidates = np.flatnonzero((owner!=owner[i]) & (claim!=owner[i]))
        require(len(candidates)>0)
        j = rng.choice(candidates)
        claim[i],claim[j] = claim[j],claim[i]
    require(not np.any(claim==owner))
    return claim


def read(k,path):
    return pq.read_table(b.ROOT/k/path.name).to_pandas()


def pool(files,s):
    profiles,ids,base,uses = [],[],[],[]
    for path in files:
        m = read("manifest",path)
        m = m[(m.split==s)&(m.status5==0)]
        tab = pq.read_table(b.ROOT/"profiles5"/path.name)
        require(tab.column_names==b.PROFILE)
        profiles.append(tab.to_pandas().to_numpy()[m.profile5])
        ids.append(m.participant_id.to_numpy())
        base.append(m.status1.to_numpy()==0)
        uses.append(m.usable.to_numpy()-5)
    uid = np.concatenate(ids)
    require(np.all(np.diff(uid)>0))
    owner = np.repeat(np.arange(len(uid)),np.concatenate(uses))
    return uid,np.concatenate(profiles),np.concatenate(base),owner


def plan(path,s,uid,base,owner,claims,start):
    a = read("attempts",path)
    probes = read("probes5",path)
    m = read("manifest",path)
    rows = probes[probes.attempt.isin(a.index[a.participant_id.isin(m.participant_id[m.split==s])])]
    idx = rows.attempt.to_numpy()
    end = start+len(idx)
    actual = owner[start:end]
    wrong = claims[start:end]
    require(np.array_equal(uid[actual],a.participant_id.to_numpy()[idx]))
    common = base[actual]&base[wrong]&(a.role1.to_numpy()[idx]==2)
    claimed = np.r_[actual,wrong]
    audit = dict(actual=np.tile(uid[actual],2),claimed=uid[claimed],attempt=np.tile(idx,2),
                 vector=np.tile(rows.vector.to_numpy(),2),common=np.tile(common,2),
                 label=np.repeat(np.array([1,0],dtype=np.int8),len(idx)))
    rng = np.random.default_rng([SEED,s,int(path.stem),17])
    perm = rng.permutation(len(claimed))
    audit = {k:v[perm] for k,v in audit.items()}
    audit["comparison_id"] = (s+1)*10**9+2*start+np.arange(len(perm))
    return audit,claimed[perm],end


def store(tab,path):
    tmp = path.with_suffix(".partial")
    pq.write_table(tab,tmp,compression="zstd",row_group_size=LIMIT)
    tmp.replace(path)


def build(mode):
    start = perf_counter()
    pilot = mode!="full"
    root = BASE/{"pilot":"pilot","interrupt":"recovery","resume":"recovery","full":"v1"}[mode]
    root.mkdir(parents=True,exist_ok=True)
    require(len(FILES)==169)
    files = FILES[:3] if pilot else FILES
    sha = source(files)
    config = p.checksum([p.digest(Path(__file__)),p.digest(Path(d.__file__)),d.COLUMNS,SEED,LIMIT,np.__version__,pa.__version__])
    totals = {}
    for s,name in enumerate(PARTS[:1] if pilot else PARTS):
        uid,profiles,base,owner = pool(files,s)
        if s==0:
            floor = d.floors(profiles)
            meta = dict(source=sha,config=config,columns=d.COLUMNS,floors=floor.tolist())
            stamp = root/"schema.json"
            if stamp.exists():
                require(p.json.loads(stamp.read_text())==meta)
            p.write(stamp,meta)
        claims = deck(owner,len(uid),s)
        folder = root/name
        for kind in ("features","audit"):
            (folder/kind).mkdir(parents=True,exist_ok=True)
        offset = common = nulls = 0
        with tqdm(total=2*len(owner),desc=name,unit="pairs",mininterval=5) as bar:
            for path in files:
                audit,claimed,offset = plan(path,s,uid,base,owner,claims,offset)
                common += int(audit["common"].sum())
                cp = folder/path.with_suffix(".json").name
                xfile,afile = [folder/k/path.name for k in ("features","audit")]
                if cp.exists():
                    rec = p.json.loads(cp.read_text())
                    require(rec["inputs"]==p.checksum(meta) and rec["features"]==p.digest(xfile)
                            and rec["audit"]==p.digest(afile))
                else:
                    tab = pq.read_table(b.ROOT/"vectors"/path.name)
                    require(tab.column_names==d.NAMES)
                    x = tab.to_pandas().to_numpy()
                    chunks = []
                    for i in range(0,len(claimed),LIMIT):
                        sl = slice(i,i+LIMIT)
                        diff = d.compare(x[audit["vector"][sl]],profiles[claimed[sl]],floor)
                        chunks.append(b.matrix(diff,d.COLUMNS))
                    feat = pa.concat_tables(chunks)
                    store(feat,xfile)
                    store(pa.table(audit),afile)
                    rec = dict(inputs=p.checksum(meta),features=p.digest(xfile),audit=p.digest(afile),
                               nulls=sum(col.null_count for col in feat.columns))
                    p.write(cp,rec)
                nulls += rec["nulls"]
                bar.update(len(claimed))
                bar.set_postfix_str(p.monitor(),refresh=False)
                if mode=="interrupt":
                    raise InterruptedError("Pilot checkpoint")
        require(offset==len(owner))
        totals[name] = dict(profiles=len(uid),genuine=offset,impostor=offset,common_probes=common//2,nulls=nulls)
    seconds = perf_counter()-start
    size = sum(f.stat().st_size for f in root.glob("*/*/*.parquet"))
    out = dict(source=sha,config=config,partitions=totals,dimensions=d.D,seconds=seconds,
               pairs_s=2*sum(v["genuine"] for v in totals.values())/seconds,peak_bytes=p.peak(),bytes=size)
    p.write(root/"summary.json" if pilot else p.c.REPORTS/"comparison_summary.json",out)
    print(out)


if __name__=="__main__":
    build(sys.argv[1])
