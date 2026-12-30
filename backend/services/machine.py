from ..policy import operating_points
import hashlib
import json
import numpy as np
from ml.config import REPORTS
from ml.features.timing import NAMES
from ml.features.enrollment import aggregate
from ml.inference.verify import load, verify
from ..config import VERSION, MODEL_HASH, THRESHOLD, PROTOCOL


def startup(path):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=MODEL_HASH:
        raise RuntimeError("Model fingerprint mismatch")
    b = load(path)
    if not (b["threshold"]==THRESHOLD and b["enrollment"]==PROTOCOL and b["name"]=="xgb7"
            and b["model"].n_features_in_==58 and b["model"].get_params()["max_depth"]==7
            and b["prep"].keep==list(range(58)) and not b["prep"].linear
            and len(b["floors"])==58 and np.all(np.isfinite(b["floors"])) and min(b["floors"])>0):
        raise RuntimeError("Incompatible pipeline")
    final = json.loads((REPORTS/"final_metrics.json").read_text())
    candidates = json.loads((REPORTS/"model_comparison.json").read_text())
    if final["model_sha256"]!=MODEL_HASH or candidates["bundle_sha256"]!=MODEL_HASH or final["threshold"]!=THRESHOLD:
        raise RuntimeError("Inconsistent evaluation reports")
    comparison = {}
    for name in candidates["primary"]:
        v = candidates["candidates"][name]["validation"]
        comparison[name] = {k:v[k] for k in ("roc_auc","average_precision","eer","n")}
        comparison[name]["balanced_accuracy"] = v["points"]["balanced"]["balanced_accuracy"]
    report = dict(version=VERSION,algorithm="XGBoost",max_depth=7,features=58,enrollment=PROTOCOL,
                  training_participants=b["inputs"]["train"]["people"],
                  validation_participants=b["inputs"]["validation"]["people"],
                  operating_points=operating_points(candidates),validation= comparison,final_test=final)
    return b,report


def nullable(values):
    return [float(v) if np.isfinite(v) else None for v in values]


def enroll(vectors):
    return nullable(aggregate(np.asarray([vectors],dtype=float))[0])


def match(bundle,vector,stored):
    profile = np.asarray(stored,dtype=float)
    scores,accepted = verify(bundle,vector,profile)
    if not np.isfinite(scores[0]):
        raise RuntimeError("Invalid inference result")
    summary = {}
    for key in ("hold_median","iki_median","iki_mad","rollover_ratio","pause_ratio","keys_per_min"):
        j = NAMES.index(key)
        current,center = nullable([vector[j],profile[j]])
        summary[key] = dict(current=current,enrolled=center)
    return float(scores[0]),bool(accepted[0]),summary
