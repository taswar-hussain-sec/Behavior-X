import unittest
import numpy as np
from ml.features.timing import live,NAMES


def sample(intervals,holds):
    d = np.cumsum([0]+intervals)
    return dict(zip(NAMES,live(d,d+holds)))


class FeatureTests(unittest.TestCase):
    def test_signed(self):
        x = sample([100]*10,[150,150,50,50,100,100,100,100,100,100,100])
        self.assertEqual(x["rollover_ratio"],.2)
        self.assertEqual(x["rollover_run_max"],2)
        self.assertEqual(x["overlap_mean"],50)
        self.assertEqual(x["positive_median"],50)
        self.assertEqual(x["flight_min"],-50)
        self.assertEqual(x["flight_max"],50)

    def test_pauses(self):
        x = sample([100]*4+[500]+[100]*5,50)
        self.assertEqual(x["pause_ratio"],.1)
        self.assertEqual(x["burst_median"],5.5)
        self.assertEqual(x["burst_std"],.5)
        self.assertEqual(x["within_burst_median"],100)
        self.assertAlmostEqual(x["iki_rmssd"],np.sqrt(320000/9))

    def test_ties(self):
        x = sample([0]*10,0)
        self.assertTrue(np.isnan(x["keys_per_min"]))
        self.assertTrue(np.isnan(x["local_speed_median"]))
        self.assertTrue(np.isnan(x["hold_cv"]))
        self.assertEqual(x["rollover_run_max"],0)

    def test_gaps_and_short(self):
        with self.assertRaises(ValueError):
            live(range(11),range(11),gap=True)
        with self.assertRaises(ValueError):
            live(range(10),range(10))

    def test_distributions(self):
        x = sample([200]*10,np.arange(11)*10)
        self.assertEqual(x["hold_mad"],30)
        self.assertEqual(x["hold_p10"],10)
        self.assertEqual(x["hold_iqr"],50)
        self.assertAlmostEqual(x["keys_per_min"],660000/2100)
        self.assertTrue(np.isnan(x["overlap_max"]))

    def test_versioned_roles(self):
        from ml.features.build import protocol
        import pandas as pd
        part = pd.DataFrame(dict(participant_id=[1,2],split=[0,1]))
        a = {"reason":np.zeros(30,dtype=int)}
        a["reason"][[0,4]]=2
        x = np.broadcast_to(np.arange(28.)[:,None],(28,len(NAMES))).copy()
        x[:4,0]=np.nan
        tables = protocol(a,x,part)
        self.assertEqual(len(tables["profiles1"]),1)
        self.assertEqual(len(tables["profiles5"]),2)
        self.assertEqual(list(np.flatnonzero(a["role5"][:15]==1)),[1,2,3,5,6])
        self.assertEqual(tables["profiles5"][0][0].as_py(),4.)
        self.assertIsNone(tables["profiles5"][len(NAMES)][0].as_py())
        self.assertEqual(tables["profiles5"][1][0].as_py(),2.)
        self.assertEqual(tables["profiles5"][len(NAMES)+1][0].as_py(),1.)

    def test_offset_invariance(self):
        d = np.arange(15)*100
        offset = 1700000000000
        np.testing.assert_allclose(live(d,d+50),live(d+offset,d+offset+50),equal_nan=True)
