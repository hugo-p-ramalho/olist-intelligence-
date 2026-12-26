import unittest
import pandas as pd
from previsao import first_review, windows, threshold


class ForecastTest(unittest.TestCase):
    def test_embargo(self):
        dates = pd.Series(pd.to_datetime(["2018-03-31", "2018-04-01", "2018-05-01",
                                          "2018-06-01", "2018-07-01", "2018-08-01"]))
        self.assertEqual([list(dates[m].index) for m in windows(dates)], [[0],[2],[4]])

    def test_first_answer(self):
        rows = pd.DataFrame(dict(order_id=["a"]*3, review_id=["c","b","a"],
                                 review_answer_timestamp=["2018-03-02","2018-03-01","2018-03-01"]))
        self.assertEqual(first_review(rows).loc["a","review_id"], "a")

    def test_cut(self):
        self.assertEqual(threshold([0,1,1], [.1,.3,.5]), .3)
