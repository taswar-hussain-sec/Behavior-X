import tempfile
from pathlib import Path
from unittest import TestCase
import numpy as np
from sklearn.metrics import roc_curve,roc_auc_score,average_precision_score
from ml.evaluation.final import frozen,read,MODEL,HASH,sha,reserve,FINAL,T,cached
from ml.evaluation.interface import ordered_verify,fixtures,NAMES
from ml.evaluation.statistics import weighted,weights


class FinalEvaluation(TestCase):
    def test_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            reserve(p/"lock",p/"result")
            with self.assertRaises(FileExistsError):
                reserve(p/"lock",p/"result")
            (p/"result").touch()
            with self.assertRaises(FileExistsError):
                reserve(p/"lock2",p/"result")

    def test_identity_multiplicity(self):
        w = weights(np.array([2,3,0]),np.array([0,0,1,1]),np.array([0,1,0,2]))
        np.testing.assert_array_equal(w,[2,6,6,0])

    def test_ties(self):
        r = weighted(np.array([1.,1.]),np.array([1.,1.]),1)
        for k in ["roc_auc","average_precision","eer","far","frr"]:
            self.assertAlmostEqual(r[k],.5)

    def test_artifact(self):
        self.assertEqual(sha(MODEL),HASH)
        self.assertEqual(frozen()["threshold"],T)

    def test_interface(self):
        b = frozen()
        x,m = fixtures()
        s,a = ordered_verify(b,x,m,NAMES)
        self.assertTrue(np.isnan(x).any() and np.isfinite(s).all())
        self.assertEqual(a[0],s[0]>=T)
        z,_ = ordered_verify(frozen(),np.stack([x,x]),np.stack([m,m]),NAMES)
        np.testing.assert_allclose(z,s[0])

    def test_invalid(self):
        b = frozen()
        x,m = fixtures()
        for v,w,cols in [(x,m,NAMES[::-1]),(x[:-1],m,NAMES),(x,m[:-1],NAMES),
                         (x*0+np.nan,m,NAMES),(np.full(58,np.inf),m,NAMES)]:
            with self.assertRaises(ValueError):
                ordered_verify(b,v,w,cols)

    def test_cached_rates(self):
        s,y,a,b = cached()
        self.assertEqual(len(s),495636)
        self.assertEqual(len(np.unique(a)),25215)
        np.testing.assert_array_equal(y,a==b)
        result = read(FINAL)
        metrics = result["metrics"]
        self.assertEqual(result["threshold"],T)
        self.assertEqual(result["matrix"],np.bincount(2*y+(s>=T),minlength=4).reshape(2,2).tolist())
        self.assertAlmostEqual(metrics["roc_auc"],roc_auc_score(y,s))
        self.assertAlmostEqual(metrics["average_precision"],average_precision_score(y,s))
        far,tpr,_ = roc_curve(y,s,drop_intermediate=False)
        self.assertAlmostEqual(metrics["eer"],np.interp(0,far+tpr-1,far))
        for k,(lo,hi) in result["ci95"].items():
            self.assertTrue(0<=lo<=metrics[k]<=hi<=1)
