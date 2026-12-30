"""Stream verified Aalto logs to resumable participant-aligned shards."""
import hashlib
import json
import random
import shutil
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter

import pyarrow as pa
import pyarrow.parquet as pq
from tqdm import tqdm

from ml import config as c
from .create_splits import assign
from .inspect_dataset import inventory, guard, peak

HEADER = b"PARTICIPANT_ID TEST_SECTION_ID SENTENCE USER_INPUT KEYSTROKE_ID PRESS_TIME RELEASE_TIME LETTER KEYCODE".split()
FLAGS = "missing_letter encoding zero_hold long_hold tied_press rollover long_pause gap_before reordered ambiguous_section singleton".split()
REASONS = "malformed missing_timestamp invalid_numeric wrong_owner negative_hold duplicate conflicting_id".split()
NAMES = "participant_id test_section_id keystroke_id press_time release_time keycode sentence_order original_event_order flags role".split()
SCHEMA = pa.schema([pa.field(k, t, nullable=False) for k,t in zip(NAMES,
    [pa.int64()]*6+[pa.int32(),pa.int32(),pa.uint16(),pa.uint8()])])
FIELDS = ("participant_id raw valid excluded attempts qualifying eligible shard split empty_file "
          "section_id_inversions source_reversals").split()+REASONS+FLAGS
MANIFEST = pa.schema([pa.field(k, pa.int64(), nullable=False) for k in FIELDS])
WIDTH = 1000
ROOT = c.PROCESSED / "phase3"
PILOT = c.PROCESSED / "pilot"
REPORT = c.REPORTS / "preprocessing_summary.json"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True)+"\n")
    tmp.replace(path)


def fingerprint():
    paths = [Path(__file__), Path(c.__file__), Path(__file__).with_name("create_splits.py"),
             Path(__file__).with_name("inspect_dataset.py")]
    key = [digest(p) for p in paths]+[pa.__version__,sys.version, c.RANDOM_SEED, c.EVENT_BATCH_SIZE]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def source():
    expected = json.loads((c.REPORTS/"dataset_inspection.json").read_text())["archive"]
    sha = digest(c.ARCHIVE)
    if sha != expected["sha256"]:
        raise ValueError("ZIP differs from Phase 2")
    return dict(archive=sha, config=fingerprint(), files=expected["participant_files"])


def pilot_ids(ids):
    return random.Random(c.RANDOM_SEED).sample(sorted(ids), 2000)


def parse(uid, stream):
    result = Counter(participant_id=uid, split=-1)
    groups = defaultdict(list)
    seen = {}
    header = next(stream,b"")
    if header and header.rstrip(b"\r\n").split(b"\t") != HEADER:
        raise ValueError("Unknown log header")
    for order, raw in enumerate(stream,1):
        result["raw"] += 1
        row = raw.rstrip(b"\r\n").split(b"\t")
        if len(row)!=9:
            result["malformed"] += 1
            continue
        if row[5] in (b"",b"NULL",b"\\N") or row[6] in (b"",b"NULL",b"\\N"):
            result["missing_timestamp"] += 1
            continue
        try:
            owner, sid, key, down, up, code = nums = tuple(int(row[i]) for i in (0,1,4,5,6,8))
        except ValueError:
            result["invalid_numeric"] += 1
            continue
        if min(nums)<0 or max(nums)>=2**63 or min(down,up)==0:
            result["invalid_numeric"] += 1
            continue
        if owner != uid:
            result["wrong_owner"] += 1
            continue
        if up < down:
            result["negative_hold"] += 1
            continue
        if key in seen:
            result["duplicate" if seen[key]==nums else "conflicting_id"] += 1
            continue
        seen[key] = nums
        flags = int(row[7] in (b"",b"NULL",b"\\N"))
        try:
            raw.decode()
        except UnicodeDecodeError:
            flags |= 2
        flags |= 4*(up==down) | 8*(up-down>1000)
        groups[sid].append((down,order,up,key,code,flags))

    for group in groups.values():
        result["source_reversals"] += sum(a[0]>b[0] for a,b in zip(group,group[1:]))
        group.sort()
    sections = sorted(groups, key=lambda k: groups[k][0][:2])
    result["section_id_inversions"] = sum(a>b for a,b in zip(sections,sections[1:]))
    result["attempts"] = len(groups)
    result["qualifying"] = sum(len(g)>=2 for g in groups.values())
    result["eligible"] = int(result["qualifying"]>=2)
    result["empty_file"] = int(not result["raw"])
    out = []
    end = -1
    enrolled = False
    for rank,sid in enumerate(sections,1):
        group = groups[sid]
        ambiguous = group[0][0]<=end
        end = max(end,max(e[2] for e in group))
        role = 0
        if result["eligible"] and len(group)>=2:
            role = 2 if enrolled else 1
            enrolled = True
        for i,(down,order,up,key,code,flags) in enumerate(group):
            flags |= 512*ambiguous | 1024*(len(group)==1)
            if i:
                prev, pos, release = group[i-1][:3]
                if order != pos+1:
                    flags |= 128
                if order < pos:
                    flags |= 256
                flags |= 16*(down==prev) | 32*(down<release) | 64*(down-prev>2000)
            out.append((uid,sid,key,down,up,code,rank,order,flags,role))
            while flags:
                bit = flags & -flags
                result[FLAGS[bit.bit_length()-1]] += 1
                flags -= bit
    result["valid"] = len(out)
    result["excluded"] = result["raw"]-len(out)
    return out, {k:result[k] for k in FIELDS}


def monitor():
    guard()
    free = shutil.disk_usage(c.PROCESSED).free
    if free < 2*c.GIB:
        raise OSError("Disk reserve reached")
    return f"peak {peak()/2**20:.0f} MiB free {free/c.GIB:.1f} GiB"


def table(rows):
    return pa.Table.from_arrays([pa.array(col,type=f.type) for col,f in zip(zip(*rows),SCHEMA)],schema=SCHEMA)


def shard(z,files,ids,index,path,bar):
    tmp = path.with_suffix(".partial")
    batch, records = [], []
    with pq.ParquetWriter(tmp,SCHEMA,compression="zstd") as writer:
        for uid in ids:
            with z.open(files[uid]) as stream:
                rows, rec = parse(uid,stream)
            rec["shard"] = index
            records.append(rec)
            batch.extend(rows)
            if len(batch)>=c.EVENT_BATCH_SIZE:
                writer.write_table(table(batch))
                batch.clear()
                bar.set_postfix_str(monitor(),refresh=False)
            bar.update()
        if batch:
            writer.write_table(table(batch))
    tmp.replace(path)
    return records


def run(root, pilot=False, interrupt=False):
    start = perf_counter()
    root.mkdir(parents=True,exist_ok=True)
    state = source() | {"pilot":pilot}
    stamp = root/"run.json"
    if stamp.exists():
        if json.loads(stamp.read_text())!=state:
            raise ValueError("Incompatible checkpoint")
    elif any(root.iterdir()):
        raise ValueError("Unrecognized output directory")
    write(stamp,state)
    monitor()
    records, paths = [], []
    with zipfile.ZipFile(c.ARCHIVE) as z:
        files,_ = inventory(z)
        if len(files)!=state["files"]:
            raise ValueError("Inventory changed")
        inspected = pilot_ids(files)
        ids = inspected if pilot else sorted(files)
        with tqdm(total=len(ids),unit="files",mininterval=10,desc=root.name) as bar:
            for i,offset in enumerate(range(0,len(ids),WIDTH)):
                path = root/f"events-{i:04}.parquet"
                paths.append(path)
                cp = path.with_suffix(".json")
                part = ids[offset:offset+WIDTH]
                if cp.exists():
                    info = json.loads(cp.read_text())
                    block = info["records"]
                    if (info["sha"]!=digest(path) or [r["participant_id"] for r in block]!=part
                            or info["records_sha"]!=checksum(block)):
                        raise ValueError("Damaged checkpoint")
                    bar.update(len(part))
                else:
                    block = shard(z,files,part,i,path,bar)
                    write(cp,dict(sha=digest(path),records=block,records_sha=checksum(block)))
                records.extend(block)
                monitor()
                if interrupt and i==0:
                    raise InterruptedError("Pilot interruption after first commit")
    eligible = [r["participant_id"] for r in records if r["eligible"]]
    splits = assign(eligible, [] if pilot else inspected)
    for r in records:
        r["split"] = splits.get(r["participant_id"],-1)
    manifest = root/"manifest.parquet"
    tmp = manifest.with_suffix(".partial")
    pq.write_table(pa.Table.from_pylist(records,schema=MANIFEST),tmp,compression="zstd")
    tmp.replace(manifest)
    monitor()
    totals = {k:sum(r[k] for r in records) for k in FIELDS if k not in ("participant_id","shard","split")}
    elapsed = perf_counter()-start
    paths.append(manifest)
    size = sum(p.stat().st_size for p in paths)
    summary = dict(**state, processed=len(ids), totals=totals, shards=len(paths)-1,
                   attempts_distribution=dict(Counter(r["attempts"] for r in records)),
                   splits=dict(Counter(splits.values())), seconds=elapsed,
                   files_s=len(ids)/elapsed, events_s=totals["valid"]/elapsed,
                   retention_pct=100*totals["valid"]/totals["raw"], peak_bytes=peak(),
                   parquet_bytes=size, allocated_bytes=sum(p.stat().st_blocks*512 for p in paths),
                   projected_seconds=elapsed*len(files)/len(ids), projected_bytes=size*len(files)//len(ids))
    write(root/"summary.json" if pilot else REPORT,summary)
    print(json.dumps(summary),flush=True)


def checksum(block):
    return hashlib.sha256(json.dumps(block,sort_keys=True).encode()).hexdigest()


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["pilot","interrupt","resume","full"])
    mode = parser.parse_args().mode
    try:
        run({"pilot":PILOT,"full":ROOT}.get(mode,c.PROCESSED/"recovery"),mode!="full",mode=="interrupt")
    except BaseException as exc:
        with (c.PROCESSED/"failures.log").open("a") as log:
            print(mode,type(exc).__name__,file=log)
        raise
