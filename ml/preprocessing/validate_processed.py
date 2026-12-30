"""Audit every stored row against source bytes and independent invariants."""
import sys
import json
import zipfile
from collections import Counter
from itertools import groupby
from time import perf_counter

import pyarrow.parquet as pq
from tqdm import tqdm

from . import preprocess_dataset as p


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_user(r, rows, stream):
    uid = r["participant_id"]
    next(stream,None)
    raw = list(stream)
    require(len(raw)==r["raw"]==r["valid"]+r["excluded"],"raw reconciliation")
    require(sum(r[k] for k in p.REASONS)==r["excluded"],"exclusion accounting")
    keys, positions, sections = set(), set(), set()
    previous = (-1,-1)
    qualifying = 0
    for rank,(sid,it) in enumerate(groupby(rows,lambda x:x[1]),1):
        events = list(it)
        require(sid not in sections and (events[0][3],events[0][7])>previous,"section chronology")
        previous = events[0][3],events[0][7]
        sections.add(sid)
        qualifying += len(events)>1
        expected = min(2,qualifying) if r["eligible"] and len(events)>1 else 0
        for i,row in enumerate(events):
            owner,_,key,down,up,code,order,pos,flags,role = row
            require(owner==uid and key not in keys and pos not in positions and 0<pos<=len(raw),"identity")
            keys.add(key)
            positions.add(pos)
            fields = raw[pos-1].rstrip(b"\r\n").split(b"\t")
            require(len(fields)==9 and tuple(map(int,fields[:2]+fields[4:7]+fields[8:]))==row[:6],"source mismatch")
            require(0<down<=up and order==rank and role==expected,"timing or role")
            if i:
                prior = events[i-1]
                require((down,pos)>(prior[3],prior[7]),"event ordering")
                require(bool(flags&128)==(pos!=prior[7]+1),"gap")
                require(bool(flags&32)==(down<prior[4]),"rollover")
            else:
                require(not flags & (16|32|64|128|256),"boundary")
    require(len(keys)==r["valid"] and len(sections)==r["attempts"],"counts")
    require(qualifying==r["qualifying"] and r["eligible"]==int(qualifying>=2),"eligibility")


def validate(pilot):
    start = perf_counter()
    root = p.PILOT if pilot else p.ROOT
    summary = json.loads((root/"summary.json" if pilot else p.REPORT).read_text())
    state = p.source()
    require(json.loads((root/"run.json").read_text())==state|{"pilot":pilot},"fingerprints")
    with zipfile.ZipFile(p.c.ARCHIVE) as z:
        files,_ = p.inventory(z)
        audited = p.pilot_ids(files)
        ids = audited if pilot else sorted(files)
        manifest = pq.ParquetFile(root/"manifest.parquet")
        require(manifest.schema_arrow==p.MANIFEST and manifest.metadata.num_rows==len(ids),"manifest")
        paths = sorted(root.glob("events-*.parquet"))
        require(len(paths)==summary["shards"]==(len(ids)+p.WIDTH-1)//p.WIDTH,"shard count")
        splits = {}
        totals = Counter()
        batches = manifest.iter_batches(batch_size=p.WIDTH)
        for index,path in enumerate(tqdm(paths,desc="Audit",mininterval=15)):
            cp = json.loads(path.with_suffix(".json").read_text())
            require(path.name==f"events-{index:04}.parquet" and p.digest(path)==cp["sha"],"shard hash")
            shard = pq.ParquetFile(path)
            require(shard.schema_arrow==p.SCHEMA,"schema")
            records = next(batches).to_pylist()
            require([r["participant_id"] for r in records]==ids[index*p.WIDTH:(index+1)*p.WIDTH],"inventory")
            require(sum(r["valid"] for r in records)==shard.metadata.num_rows,"event total")
            def read():
                for batch in shard.iter_batches(batch_size=32768):
                    p.guard()
                    require(all(not col.null_count for col in batch.columns),"null")
                    yield from zip(*(col.to_pylist() for col in batch.columns))
            rows = read()
            for r in records:
                uid = r["participant_id"]
                require(r["shard"]==index and r["empty_file"]==int(not r["raw"]),"manifest mapping")
                with z.open(files[uid]) as stream:
                    check_user(r,[next(rows) for _ in range(r["valid"])],stream)
                totals.update({k:r[k] for k in summary["totals"]})
                if r["eligible"]:
                    require(uid not in splits and r["split"] in (0,1,2),"duplicate or invalid assignment")
                    splits[uid] = r["split"]
                else:
                    require(r["split"]==-1,"ineligible assignment")
            require(next(rows,None) is None,"trailing rows")
    n = len(splits)
    sizes = Counter(splits.values())
    require(sizes[0]==round(.7*n) and sizes[1]==round(.15*n),"proportions")
    require(splits==p.assign(list(splits),[] if pilot else audited),"reproducibility")
    require(totals==summary["totals"] and summary["peak_bytes"]<=p.c.MEMORY_LIMIT_BYTES,"summary")
    require(p.digest(p.c.ARCHIVE)==state["archive"],"archive changed")
    result = dict(passed=True,files=len(ids),shards=len(paths),events=totals["valid"],splits=dict(sizes),
                  overlap=0,role_overlap=0,archive=state["archive"],peak_bytes=p.peak(),seconds=perf_counter()-start)
    if pilot:
        recovery = p.c.PROCESSED/"recovery"
        require(all(p.digest(path)==p.digest(recovery/path.name) for path in root.glob("*.parquet")),"resume")
        result["resume_identical"]=True
        p.write(p.c.REPORTS/"pilot_summary.json",dict(benchmark=summary,validation=result))
    else:
        p.write(p.c.REPORTS/"validation_summary.json",result)
    print(result)


if __name__=="__main__":
    validate("--pilot" in sys.argv)
