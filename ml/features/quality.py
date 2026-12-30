"""Training-only timing audit before freezing feature definitions."""
from collections import Counter
import numpy as np
import pyarrow.parquet as pq
from tqdm import tqdm
from ml.preprocessing import preprocess_dataset as p


def audit():
    m = pq.read_table(p.ROOT/"manifest.parquet").to_pandas()
    train = m[m.split==0]
    totals = Counter({k:int(train[k].sum()) for k in p.FLAGS+["valid","attempts","section_id_inversions"]})
    for shard, part in tqdm(train.groupby("shard"),mininterval=10):
        t = pq.read_table(p.ROOT/f"events-{shard:04}.parquet",columns=["participant_id","sentence_order","press_time","release_time","flags"])
        uid,order,down,up,flags = [x.to_numpy() for x in t.columns]
        idx = np.flatnonzero(np.r_[True,(uid[1:]!=uid[:-1])|(order[1:]!=order[:-1])])
        mask = np.isin(uid[idx],part.participant_id)
        n = np.diff(np.r_[idx,len(uid)])
        end = np.maximum.reduceat(up,idx)
        prev = np.r_[-1,end[:-1]]
        totals["touch_previous"] += int((mask & (order[idx]>1) & (down[idx]<=prev)).sum())
        totals["gap_attempts"] += int((mask & (np.bitwise_or.reduceat(flags,idx)&128!=0)).sum())
        for limit in [10,15,20]:
            totals[f"under_{limit}"] += int((mask & (n<limit)).sum())
        p.guard()
    print(totals)
    p.write(p.c.REPORTS/"feature_analysis"/"training_quality.json",dict(totals))


if __name__=="__main__":
    audit()
