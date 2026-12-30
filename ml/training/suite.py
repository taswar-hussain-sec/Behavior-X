from .monitor import run
from .data import REPORT,OUT,sha,check
import json


def suite(names):
    for name in names:
        path = REPORT/f"{name}.json"
        if path.exists() and (REPORT/f"fit_{name}_resources.json").exists():
            info = json.loads(path.read_text())
            check(info["model_hash"]==sha(OUT/f"{name}.joblib"))
            check(info["input_hash"]==sha(REPORT/("inputs.json" if info["variant"]=="main" else "ablation_inputs.json")))
            continue
        run("fit",name)


if __name__=="__main__":
    suite(["lr","hist","xgb","forest","lr_ind","xgb7"])
