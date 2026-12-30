from unittest import TestCase
import numpy as np
from ml.comparisons.distance import compare, floors, indicators, aggregate, D
from ml.comparisons.build import deck


class ComparisonTests(TestCase):
    def setUp(self):
        self.x = np.full(D,-2.)
        self.m = np.full(D,2.)
        self.f = np.full(D,2.)

    def test_scale(self):
        mad = np.full(D,4.)
        mad[:2] = [0,np.nan]
        y = compare(self.x,np.r_[self.m,mad],self.f)
        np.testing.assert_allclose(y[:3],[2,2,4/(4*1.4826)])
        self.assertAlmostEqual(aggregate(y),4/(4*1.4826))

    def test_missing(self):
        self.m[[0,2]]=np.nan
        self.x[[1,2]]=np.nan
        self.assertEqual(np.isnan(compare(self.x,self.m,self.f)).sum(),3)
        self.assertEqual(indicators(self.x,self.m)[:3].tolist(),[[False,True],[True,False],[True,True]])

    def test_alternatives(self):
        self.assertEqual(compare(self.x,self.m,self.f,"absolute")[0],4)
        self.assertAlmostEqual(compare(self.x,self.m,self.f,"relative")[0],8/6)
        self.assertEqual(compare(self.x,self.m,self.f)[0],2)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            compare(self.x,self.m,self.f*0)
        with self.assertRaises(ValueError):
            compare(self.x,np.r_[self.m,-self.f],self.f)

    def test_floor(self):
        train = np.array([np.r_[self.m,self.f*i] for i in [0,1,2,3]])
        np.testing.assert_allclose(floors(train),1.4826*2)

    def test_balance(self):
        owners = np.repeat(np.arange(101),[7]+[10]*100)
        claims = deck(owners,101,0)
        self.assertFalse((claims==owners).any())
        self.assertLessEqual(np.ptp(np.bincount(claims)),1)
        np.testing.assert_array_equal(claims,deck(owners,101,0))
