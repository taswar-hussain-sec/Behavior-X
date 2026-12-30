"""Audit the feature store independently of the batch extractor."""
from time import perf_counter
import sys
import warnings
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from . import build as b
from .build import p,t


def check(ok):
    if not ok:
        raise ValueError("Feature invariant failed")


def array(tab,names):
    check(tab.column_names==names)
    x = np.column_stack([col.to_numpy() for col in tab.columns])
    check(x.dtype==np.float64 and not np.isinf(x).any())
    check(np.isnan(x).sum()==sum(col.null_count for col in tab.columns))
    return x


def audit(pilot):
    source_files_cached = b.source_files()
    start = perf_counter()
    root = b.PILOT if pilot else b.ROOT
    report = p.json.loads((root/"summary.json" if pilot else p.c.REPORTS/"feature_summary.json").read_text())
    check(report["config"]==b.stamp())
    manifest = pq.read_table(p.ROOT/"manifest.parquet").to_pandas()
    if pilot:
        manifest = manifest[manifest.split==0].iloc[:2000]
    check(manifest.participant_id.is_unique)
    totals = p.Counter()
    counts = np.zeros((3,5),int)
    for shard,part in tqdm(manifest.groupby("shard"),mininterval=10):
        cp = p.json.loads((root/f"{shard:04}.json").read_text())
        src = source_files_cached[shard]
        check(p.digest(src)==cp["source"])
        tabs = {}
        for k in b.KINDS:
            path = root/k/f"{shard:04}.parquet"
            check(p.digest(path)==cp["outputs"][k])
            if pilot:
                check(p.digest(b.RECOVERY/k/path.name)==cp["outputs"][k])
            tabs[k] = pq.read_table(path)
            totals[k] += len(tabs[k])
            check(all(col.to_numpy().dtype.kind in "iuf" for col in tabs[k].columns))
        x = array(tabs["vectors"],t.NAMES)
        a = tabs["attempts"].to_pandas()
        m = tabs["manifest"].to_pandas()
        check(np.array_equal(m.participant_id,part.participant_id) and np.array_equal(m.split,part.split))
        check(np.array_equal(a.participant_id,np.repeat(m.participant_id,15)))
        check(np.array_equal(a["rank"],np.tile(np.arange(1,16),len(m))))
        srcdata = pq.read_table(src,columns=["participant_id","test_section_id","press_time","release_time","original_event_order","role"])
        uid,sid,d,u,pos,role = [c.to_numpy() for c in srcdata.columns]
        starts = np.flatnonzero(np.r_[True,(uid[1:]!=uid[:-1])|(sid[1:]!=sid[:-1])])
        n = np.diff(np.r_[starts,len(d)])
        end = np.maximum.reduceat(u,starts)
        prior = np.maximum.accumulate(end.reshape(-1,15),1)
        cutoff = np.c_[np.full(len(prior),-1),prior[:,:-1]].ravel()
        keep = np.isin(uid[starts],m.participant_id)
        idx = starts[keep]
        check(np.array_equal(sid[idx],a.section) and np.array_equal(role[idx],a.original_role))
        check(np.array_equal(n[keep],a["keys"]))
        gaps = np.r_[np.diff(pos)!=1,False]
        gaps[starts[1:]-1]=False
        broken = np.logical_or.reduceat(gaps,starts)
        expected = np.select([broken,d[starts]<=cutoff,n<11],[1,2,3],0)
        check(np.array_equal(expected[keep],a.reason))
        good = a.reason.to_numpy()==0
        check(np.array_equal(a.vector[good],np.arange(len(x))))
        check(np.all(a.vector[~good]==-1))
        # Independently reduce raw adjacent intervals, masking every section boundary.
        last = starts+n-1
        iki = np.r_[np.diff(d),0]
        flight = np.r_[d[1:]-u[:-1],0]
        iki[last]=flight[last]=0
        for name,values,denom in [("hold_mean",u-d,n),("iki_mean",iki,n-1),
                                  ("flight_mean",flight,n-1),("rollover_ratio",flight<0,n-1),
                                  ("pause_ratio",iki>=500,n-1)]:
            truth = np.add.reduceat(values,starts)/denom
            np.testing.assert_allclose(x[:,t.NAMES.index(name)],truth[keep][good])
        for j in np.flatnonzero(good)[::500]:
            sl = slice(idx[j],idx[j]+int(a["keys"].iat[j]))
            np.testing.assert_allclose(t.live(d[sl],u[sl]),x[a.vector.iat[j]],equal_nan=True)
        totals["nulls"] += int(np.isnan(x).sum())
        for k in (1,5):
            profiles = array(tabs[f"profiles{k}"],t.NAMES if k==1 else b.PROFILE)
            roles = a[f"role{k}"].to_numpy().reshape(-1,15)
            mask = good.reshape(-1,15)
            active = mask.sum(1)>k
            if k==1:
                active &= mask[:,0]
            check(np.array_equal(active,m[f"status{k}"]==0))
            check(np.array_equal(m[f"profile{k}"][active],np.arange(len(profiles))))
            truth = np.where(active[:,None]&mask,1+(mask.cumsum(1)>k),0)
            check(np.array_equal(roles,truth))
            probes = tabs[f"probes{k}"].to_pandas()
            check(np.array_equal(probes.attempt,np.flatnonzero(roles==2)))
            check(np.array_equal(probes.vector,a.vector.to_numpy()[roles.ravel()==2]))
            enrollment = x[a.vector.to_numpy()[roles.ravel()==1]].reshape(-1,k,len(t.NAMES))
            with warnings.catch_warnings():
                warnings.simplefilter("ignore",RuntimeWarning)
                center = np.nanmedian(enrollment,1)
                mad = np.nanmedian(abs(enrollment-center[:,None,:]),1)
            mad[np.isfinite(enrollment).sum(1)<2]=np.nan
            np.testing.assert_allclose(profiles,center if k==1 else np.c_[center,mad],equal_nan=True)
            for s in range(3):
                sub = roles[m.split==s]
                counts[s,1 if k==1 else 3] += int((sub==1).sum())//k
                counts[s,2 if k==1 else 4] += int((sub==2).sum())
        counts[:,0] += np.bincount(m.split,minlength=3)
        p.guard()
    check(all(report["counts"][k]==v for k,v in totals.items()))
    check(all(len(list((root/k).glob("*.parquet")))==report["shards"] for k in b.KINDS))
    result = dict(passed=True,counts=dict(totals),split_columns="people profiles1 probes1 profiles5 probes5",
                  splits=counts.tolist(),participant_overlap=0,role_overlap=0,
                  peak_bytes=p.peak(),seconds=perf_counter()-start)
    if pilot:
        result.update(resume_identical=True,pilot=report)
    p.write(p.c.REPORTS/("feature_pilot.json" if pilot else "feature_validation.json"),result)
    print(result)


if __name__=="__main__":
    audit("--pilot" in sys.argv)
