import unittest

import pandas as pd

from pipeline import evaluate, integrate


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.orders = pd.DataFrame(dict(order_id=list("abcd"), customer_id=list("1122")))
        self.customers = pd.DataFrame(dict(customer_id=list("12"), customer_state=["SP", "RJ"]))

    def test_keys(self):
        with self.assertRaises(ValueError):
            integrate(self.orders, self.customers.iloc[:1])
        with self.assertRaises(ValueError):
            integrate(self.orders, pd.concat([self.customers]*2))
        with self.assertRaises(ValueError):
            integrate(pd.concat([self.orders]*2), self.customers)

    def test_calendar_cutoff_and_unknown_region(self):
        frame = integrate(self.orders, self.customers)
        frame["order_status"] = "delivered"
        frame["order_approved_at"] = ["2018-01-01"]*2 + ["2018-05-01", "2018-07-01"]
        frame["order_estimated_delivery_date"] = [
            "2018-02-01", "2018-05-01", "2018-05-02", "2018-07-02"]
        frame["order_delivered_customer_date"] = [
            "2018-02-01 23:59", "2018-04-30 08:00", "2018-05-03 00:00", "2018-07-02 12:00"]
        result = evaluate(frame, pd.Timestamp("2018-05-01"), pd.Timestamp("2018-07-01"))
        self.assertEqual(result["treino"], 1)
        self.assertEqual(result["avaliacao"], 1)
        self.assertEqual(result["atrasados"], 1)
        self.assertEqual(result["brier_uf"], 1)
