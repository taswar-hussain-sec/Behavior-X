import tempfile
import unittest
from unittest.mock import patch
import joblib
import numpy as np
from sklearn.linear_model import LogisticRegression
from ml.training import data
from ml.training.metrics import evaluate,metrics
from ml.inference.verify import Prep,verify,load,scores


class TrainingTests(unittest.TestCase):
    def test_forbidden_before_io(self):
        with patch("numpy.load") as reader:
            for k in ["test","../test","train/../test"]:
                with self.assertRaises(ValueError):
                    data.load(k)
            reader.assert_not_called()
        self.assertNotEqual(data.folder("train"),data.folder("validation"))

    def test_allowlist(self):
        data.allow(data.COLUMNS)
        for cols in [data.COLUMNS[::-1],data.COLUMNS+["actual"],["label"]+data.COLUMNS[1:]]:
            with self.assertRaises(ValueError):
                data.allow(cols)

    def test_preprocessing(self):
        x = np.tile(np.arange(5.)[:,None],(1,58))
        x[0,0] = np.nan
        prep = Prep(True,True).fit(x)
        self.assertEqual(prep.medians[0],2.5)
        before = prep.scaler.mean_.copy()
        out = prep.transform(x*1000)
        self.assertEqual(out.shape,(5,59))
        self.assertTrue(np.isfinite(out).all())
        np.testing.assert_array_equal(before,prep.scaler.mean_)
        self.assertTrue(np.isnan(Prep(False).transform(x)[0,0]))

    def test_rates(self):
        y = np.array([1,1,0,0,0])
        scores = np.array([.6,.4,.6,.3,.1])
        r = metrics(y,scores,.6)
        self.assertEqual(r["matrix"],[[2,1],[1,1]])
        self.assertEqual(r["far"],1/3)
        self.assertEqual(r["frr"],.5)
        v = evaluate(y,scores)
        self.assertAlmostEqual(v["points"]["balanced"]["threshold"],.4)
        self.assertEqual(v["points"]["far1"]["far"],0)

    def test_equal_scores(self):
        r = evaluate(np.array([0,1]),np.array([.5,.5]))
        self.assertAlmostEqual(r["eer"],.5)
        self.assertEqual(r["points"]["balanced"]["far"],0)

    def test_serialization(self):
        x = np.tile(np.arange(6.)[:,None],(1,58))
        prep = Prep(True).fit(x)
        model = LogisticRegression().fit(prep.transform(x),[1,1,1,0,0,0])
        bundle = dict(model=model,prep=prep,columns=data.COLUMNS,representation="robust_v1",
                      threshold=.5,floors=np.ones(58))
        with tempfile.TemporaryDirectory() as tmp:
            path = tmp+"/model.joblib"
            joblib.dump(bundle,path)
            restored = load(path)
        expected = scores(bundle,x)
        batch,labels = verify(restored,x,np.zeros((6,116)))
        np.testing.assert_allclose(batch,expected)
        np.testing.assert_array_equal(labels,expected>=.5)
        single,_ = verify(restored,x[0],np.zeros(116))
        self.assertAlmostEqual(single[0],batch[0])
