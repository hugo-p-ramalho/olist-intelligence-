import unittest
import pandas as pd
from comercial import aggregate, repeat90, rfm


class CommercialTest(unittest.TestCase):
    def test_details(self):
        rows = pd.DataFrame(dict(order_id=["a", "a"], seq=[1, 2], price=["0.10", "0.20"]))
        self.assertEqual(aggregate(rows, "seq", ["price"]).loc["a", "price"], 30)
        with self.assertRaises(ValueError):
            aggregate(pd.concat([rows, rows]), "seq", ["price"])

    def test_clients(self):
        sales = pd.DataFrame(dict(customer_unique_id=list("aabbc"), price=[100]*5,
                                  order_purchase_timestamp=["2018-01-01", "2018-04-01",
                                                            "2018-01-01", "2018-01-01", "2018-04-01"]))
        self.assertEqual(repeat90(sales), dict(elegiveis=2, recompra=1))
        self.assertEqual(rfm(sales).loc["a"].tolist(), [2, 2, 1])
