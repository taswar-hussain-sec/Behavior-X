"""Build matched ablations from allowed comparison IDs with projected Phase 4 rows."""
import json
import numpy as np
import polars as pl
import pyarrow.parquet as pq
from tqdm import tqdm
from .data import CACHE,REPORT,COLUMNS,SOURCE,folder,check,sha,save,c
from ml.comparisons.distance import compare,NAMES

ROOT = c.FEATURES/"timing_v1"


def projected(kind,path,rows):
    indices = np.asarray(rows,dtype=np.uint32)
    unique,inverse = np.unique(indices,return_inverse=True)
    frame = (pl.scan_parquet(ROOT/kind/path.name,row_index_name="_row")
             .filter(pl.col("_row").is_in(unique)).collect())
    check(np.array_equal(frame["_row"].to_numpy(),unique))
    return frame.drop("_row").to_numpy()[inverse]


def build():
    result = {}
    floor = np.array(json.loads((SOURCE/"schema.json").read_text())["floors"])
    for split,n in [("train",1155558),("validation",247708)]:
        src = folder(split)
        paths = sorted((src/"audit").glob("*.parquet"))
        tables = {v:[np.lib.format.open_memmap(CACHE/f"{v}_{split}{k}.npy","w+",dtype,shape)
                    for k,dtype,shape in [("X",np.float32,(n*2,58)),("y",np.uint8,(n*2,))]]
                  for v in ("one","five","matched")}
        ids,one,five = [],[],[]
        for path in paths:
            m = pq.read_table(ROOT/"manifest"/path.name).to_pandas()
            m = m[(m.split==int(split=="validation"))&(m.status1==0)&(m.status5==0)]
            ids.append(m.participant_id.to_numpy())
            one.append(projected("profiles1",path,m.profile1))
            five.append(projected("profiles5",path,m.profile5))
        uid = np.concatenate(ids)
        m1,m5 = np.concatenate(one),np.concatenate(five)
        del one,five
        offset = 0
        for path in tqdm(paths,desc=split,mininterval=10):
            a = pq.read_table(path).to_pandas()
            ref = pq.read_table(src/"features"/path.name).to_pandas().to_numpy()[a.common]
            a = a[a.common]
            ix = np.searchsorted(uid,a.claimed)
            check(np.array_equal(uid[ix],a.claimed))
            probe = projected("vectors",path,a.vector)
            np.testing.assert_allclose(compare(probe,m5[ix],floor),ref,rtol=1e-10,equal_nan=True)
            sl = slice(offset,offset+len(a))
            for k,profile in [("one",m1),("five",m5),("matched",None)]:
                tables[k][0][sl] = ref if profile is None else compare(probe,profile[ix],floor,"absolute")
                tables[k][1][sl] = a.label
            offset += len(a)
        check(offset==n*2)
        result[split]={}
        for k,(x,y) in tables.items():
            x.flush()
            y.flush()
            result[split][k]=[sha(CACHE/f"{k}_{split}{col}.npy") for col in "Xy"]
        del tables,x,y,m1,m5
    save(REPORT/"ablation_inputs.json",result)


if __name__=="__main__":
    build()
