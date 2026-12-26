import unittest

import numpy as np
import pandas as pd

from calibracao import interval, periods


class CalibrationTest(unittest.TestCase):
    def test_cutoffs(self):
        a = pd.Series(pd.to_datetime(["2018-03-31", "2018-04-01", "2018-06-01",
                                      "2018-06-30", "2018-07-01", "2018-08-01",
                                      "2018-08-15", "2018-08-16"]))
        train, cal, test = periods(a)
        self.assertEqual([list(a[m].index) for m in (train, cal, test)], [[0],[2,3],[5,6]])
        self.assertLess(a[cal].max() + pd.Timedelta(days=30), a[test].min())

    def test_paired_sign(self):
        y = np.array([0,1,1])
        self.assertEqual(interval(y,y,1-y,[1,1,2]), [-1.,-1.])
        self.assertEqual(interval(y,y,y,[1,1,2]), [0.,0.])
