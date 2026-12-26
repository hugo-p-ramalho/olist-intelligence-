import json
import unittest
from pathlib import Path

ROOT = Path(__file__).parent


class TestPainel(unittest.TestCase):
    def test_totals(self):
        data = json.loads((ROOT/"painel/dados.json").read_text())
        sales = json.loads((ROOT/"comercial.json").read_text())
        log = json.loads((ROOT/"resultados.json").read_text())
        for month, values in sales["mensal"].items():
            rows = [r for r in data["series"] if r["mes"] == month]
            self.assertEqual(sum(r["valor"] for r in rows), values["centavos"])
            self.assertEqual(sum(r["pedidos"] for r in rows), values["pedidos"])
        self.assertEqual(sum(r["base"] for r in data["series"]), log["elegiveis"])
        self.assertEqual(sum(r["atrasos"] for r in data["series"]), log["atrasados"])
        self.assertEqual(sum(r["clientes"] for r in data["segmentos"]), sales["clientes"])
