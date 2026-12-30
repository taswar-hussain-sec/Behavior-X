"""Allowed development partitions only. Model input never includes audit fields."""
import hashlib
import json
import os
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from ml import config as c
from ml.comparisons.distance import COLUMNS

SOURCE = c.DATA/"comparisons"/"v1"
CACHE = c.DATA/"training_v1"
OUT = c.MODELS/"phase6"
REPORT = c.REPORTS/"training"
COUNTS = {"train":2313172,"validation":496016}


def check(ok,msg="Training invariant"):
    if not ok:
        raise ValueError(msg)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def save(path,obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj,indent=2,allow_nan=False,default=str)+"\n")
    tmp.replace(path)


def folder(split):
    check(split in COUNTS,"Forbidden partition")
    return SOURCE/split


def allow(names):
    check(list(names)==COLUMNS and len(names)==58,"Prediction schema mismatch")


def load(split,variant="main"):
    folder(split)
    check(variant in ("main","one","five","matched"))
    prefix = CACHE/f"{variant}_{split}"
    return tuple(np.load(str(prefix)+s+".npy",mmap_mode="c") for s in ("X","y"))


def prepare():
    CACHE.mkdir(parents=True,exist_ok=True)
    schema = SOURCE/"schema.json"
    allow(json.loads(schema.read_text())["columns"])
    info = dict(schema=sha(schema),seed=c.RANDOM_SEED)
    prior = set()
    for split,n in COUNTS.items():
        src = folder(split)
        x = np.lib.format.open_memmap(CACHE/f"main_{split}X.npy","w+",np.float32,(n,58))
        y = np.lib.format.open_memmap(CACHE/f"main_{split}y.npy","w+",np.uint8,(n,))
        people = set()
        hashes = {}
        pos = 0
        for i in tqdm(range(169),desc=split,mininterval=5):
            name = f"{i:04}.parquet"
            cp = json.loads((src/f"{i:04}.json").read_text())
            for k in ("features","audit"):
                digest = sha(src/k/name)
                check(digest==cp[k],"Comparison fingerprint mismatch")
                hashes[k+"/"+name]=digest
            tab = pq.read_table(src/"features"/name)
            allow(tab.column_names)
            a = pq.read_table(src/"audit"/name,columns=["actual","claimed","label"]).to_pandas()
            people.update(a.actual)
            people.update(a.claimed)
            check(len(a)==len(tab) and np.array_equal(a.actual==a.claimed,a.label))
            stop = pos+len(a)
            x[pos:stop] = tab.to_pandas().to_numpy()
            y[pos:stop] = a.label
            check(not np.isinf(x[pos:stop]).any() and np.nanmin(x[pos:stop])>=0)
            pos = stop
        check(pos==n and y.sum()==n//2 and prior.isdisjoint(people))
        prior.update(people)
        x.flush()
        y.flush()
        ranges = {}
        for i,col in enumerate(COLUMNS):
            v = x[:,i]
            ranges[col]=[float(np.nanmin(v)),float(np.nanmax(v)),int(np.isnan(v).sum())]
        info[split]=dict(rows=n,people=len(people),ranges_min_max_nulls=ranges,hashes=hashes,
                         cache=[sha(CACHE/f"main_{split}{k}.npy") for k in "Xy"])
        print(split,n,len(people),sum(r[2] for r in ranges.values()),flush=True)
        del x,y
    save(REPORT/"inputs.json",info)


if __name__=="__main__":
    prepare()
