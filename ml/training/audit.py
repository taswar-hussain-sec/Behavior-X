"""Check stored validation scores, operating points and source integrity."""
import json
import numpy as np
from sklearn.metrics import roc_auc_score,average_precision_score,confusion_matrix
from .data import REPORT,CACHE,OUT,SOURCE,check,sha,load,folder,save,c
from .select import PRIMARY,ABLATIONS


def audit():
    info = json.loads((REPORT/"inputs.json").read_text())
    check(sha(SOURCE/"schema.json")==info["schema"])
    for split in ("train","validation"):
        for path,digest in info[split]["hashes"].items():
            check(sha(folder(split)/path)==digest)
    summary = {}
    for name in PRIMARY+ABLATIONS:
        r = json.loads((REPORT/f"{name}.json").read_text())
        check(sha(OUT/f"{name}.joblib")==r["model_hash"])
        _,y = load("validation",r["variant"])
        pred = np.load(CACHE/f"{name}_scores.npy")
        v = r["validation"]
        check(len(y)==len(pred)==v["n"])
        np.testing.assert_allclose([roc_auc_score(y,pred),average_precision_score(y,pred)],
                                   [v["roc_auc"],v["average_precision"]],rtol=1e-10)
        for key,point in v["points"].items():
            cm = confusion_matrix(y,pred>=point["threshold"])
            np.testing.assert_array_equal(cm,point["matrix"])
            tn,fp,fn,tp = cm.ravel()
            derived = [fp/(tn+fp),fn/(tp+fn),(tn+tp)/len(y),tp/(tp+fp),tp/(tp+fn),
                       tn/(tn+fp),2*tp/(2*tp+fp+fn),.5*(tp/(tp+fn)+tn/(tn+fp))]
            np.testing.assert_allclose(derived,[point[k] for k in
                "far frr accuracy precision recall specificity f1 balanced_accuracy".split()],rtol=1e-10)
            if key in ("far1","far5"):
                check(point["far"]<=int(key[3:])/100)
        check(r["reload_max_error"]<=1e-7)
        summary[name]=dict(score_hash=sha(CACHE/f"{name}_scores.npy"),verified_points=len(v["points"]))
    save(c.REPORTS/"validation"/"audit.json",dict(passed=True,source_match=True,models=summary))
    print("Verified",len(summary),"runs")


if __name__=="__main__":
    audit()
