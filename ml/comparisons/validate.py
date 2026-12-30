"""Structural validation and deterministic replay, with no performance evaluation."""
import sys
from time import perf_counter
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from . import build as g
from .build import p,b,d,require


def audit(pilot):
    start = perf_counter()
    root = g.BASE/("pilot" if pilot else "v1")
    files = g.FILES[:3] if pilot else g.FILES
    summary = p.json.loads((root/"summary.json" if pilot else p.c.REPORTS/"comparison_summary.json").read_text())
    schema = p.json.loads((root/"schema.json").read_text())
    require(schema["columns"]==d.COLUMNS and schema["source"]==summary["source"]==g.source(files))
    floor = np.array(schema["floors"])
    partitions = {}
    seen = set()
    enrolled = set()
    for s,part in enumerate(g.PARTS[:1] if pilot else g.PARTS):
        folder = root/part
        uid,profiles,base,owner = g.pool(files,s)
        if not s:
            np.testing.assert_array_equal(floor,d.floors(profiles))
        require(seen.isdisjoint(uid) and len(np.unique(uid))==len(uid))
        seen.update(uid)
        claims = g.deck(owner,len(uid),s)
        sampled = np.zeros(len(uid),dtype=int)
        offset = positive = negative = common = nulls = 0
        for kind in ("audit","features"):
            require(sorted(f.name for f in (folder/kind).glob("*.parquet"))==[f.name for f in files])
        for path in tqdm(files,desc=part,mininterval=8):
            cp = p.json.loads((folder/path.with_suffix(".json").name).read_text())
            require(cp["inputs"]==p.checksum(schema))
            for k in ("audit","features"):
                f = folder/k/path.name
                require(p.digest(f)==cp[k])
                if pilot:
                    require(p.digest(g.BASE/"recovery"/part/k/path.name)==cp[k])
            a = pq.read_table(folder/"audit"/path.name).to_pandas()
            tab = pq.read_table(folder/"features"/path.name)
            require(tab.column_names==d.COLUMNS and all(col.type==g.pa.float64() for col in tab.columns))
            y = tab.to_pandas().to_numpy()
            require(len(y)==len(a) and not np.isinf(y).any())
            missing = int(np.isnan(y).sum())
            require(missing==sum(col.null_count for col in tab.columns))
            nulls += missing
            original = g.read("attempts",path)
            m = g.read("manifest",path)
            selection = original.participant_id.isin(m.participant_id[m.split==s])
            eligible = original[selection & (original.role5==2)]
            require(not a.duplicated(["attempt","claimed"]).any())
            require(not original[selection].duplicated(["participant_id","section"]).any())
            enroll = original[selection & (original.role5==1)]
            require((enroll.groupby("participant_id").size()==5).all())
            require(set(enroll.participant_id)==set(m.participant_id[(m.split==s)&(m.status5==0)]))
            require(not np.intersect1d(enroll.vector,a.vector).size)
            require(np.array_equal(original.participant_id.to_numpy()[a.attempt],a.actual))
            require(np.array_equal(original.vector.to_numpy()[a.attempt],a.vector))
            genuine = a.label.to_numpy()==1
            require(np.array_equal(a.label.to_numpy(),(a.actual==a.claimed).astype(int)))
            ix = np.searchsorted(uid,a.claimed)
            require(np.array_equal(uid[ix],a.claimed))
            for mask in (genuine,~genuine):
                require(np.array_equal(np.sort(a.attempt[mask]),eligible.index))
            common_mask = a.common.to_numpy()
            require(np.array_equal(np.sort(a.attempt[genuine&common_mask]),np.sort(a.attempt[~genuine&common_mask])))
            require(base[ix[common_mask]].all() and (original.role1.to_numpy()[a.attempt[common_mask]]==2).all())
            require(np.array_equal(a.comparison_id,(s+1)*10**9+2*offset+np.arange(len(a))))
            replay,_,offset = g.plan(path,s,uid,base,owner,claims,offset)
            for col,v in replay.items():
                require(np.array_equal(a[col],v))
            sampled += np.bincount(ix[~genuine],minlength=len(uid))
            positive += int(genuine.sum())
            negative += int((~genuine).sum())
            common += int((genuine&common_mask).sum())
            x = g.read("vectors",path).to_numpy()
            for i in range(0,len(a),g.LIMIT):
                sl = slice(i,i+g.LIMIT)
                values = x[a.vector.to_numpy()[sl]]
                centers,spread = np.hsplit(profiles[ix[sl]],2)
                scale = np.where(np.isnan(spread),floor,np.maximum(floor,spread*1.4826))
                expected = np.abs(values-centers)/scale
                np.testing.assert_allclose(y[sl],expected,rtol=1e-13,equal_nan=True)
            p.guard()
        require(positive==negative==offset==len(owner) and np.ptp(sampled)<=1)
        if not pilot:
            require(positive==[1156586,248008,247818][s])
        item = dict(profiles=len(uid),genuine=positive,impostor=negative,common_probes=common,nulls=nulls)
        require(item==summary["partitions"][part])
        partitions[part] = item|dict(profile_uses={str(i):int((sampled==i).sum()) for i in np.unique(sampled)})
    result = dict(passed=True,partitions=partitions,participant_overlap=0,role_overlap=0,
                  duplicate_pairs=0,source_unchanged=True,replay=True,seconds=perf_counter()-start,peak_bytes=p.peak())
    if pilot:
        result.update(byte_identical_resume=True,pilot=summary)
    p.write(p.c.REPORTS/("comparison_pilot.json" if pilot else "comparison_validation.json"),result)
    print(result)


if __name__=="__main__":
    audit("--pilot" in sys.argv)
