import unittest
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from fastapi.testclient import TestClient

from api import app, MODELOS, Pedido
from modelos import prever
from previsao import features

EX = Pedido.model_json_schema()["example"]


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def send(self, data):
        return self.client.post("/v1/previsoes", json=data)

    def test_contract(self):
        out = self.send(EX).json()
        self.assertEqual(out["versao"], self.client.get("/health").json()["versao"])
        self.assertIn("/v1/previsoes", self.client.get("/openapi.json").json()["paths"])
        self.assertEqual(self.client.get("/docs").status_code, 200)
        self.assertEqual(out["uso"], "experimental")

    def test_parity(self):
        for uf in ("SP", "AC", "RJ"):
            out = self.send(dict(EX, uf=uf)).json()
            x = features(pd.DataFrame([dict(price=12990, freight_value=1590,
                                          prazo=12, hora=14, dia=2, customer_state=uf)]))
            for key, field in (("atraso","atraso_original"), ("nota_baixa","nota_baixa_calibrada")):
                model = MODELOS[key]
                values = x.reindex(columns=model[0].feature_name(), fill_value=0)
                self.assertAlmostEqual(out[field], prever(model, values)[0], places=12)

    def test_invalid(self):
        for changes in [dict(uf="XX"), dict(frete_centavos=-1), dict(frete_centavos=True),
                        dict(mercadorias_centavos=1.5), dict(promessa="2018-07-31"),
                        dict(aprovacao=EX["aprovacao"]+"Z"), dict(nome="privado")]:
            response = self.send(EX | changes)
            self.assertEqual(response.status_code, 422)
            self.assertNotIn("privado", response.text)

    def test_repeat(self):
        expected = self.send(EX).json()
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(list(pool.map(lambda _: self.send(EX).json(), range(8))),
                             [expected]*8)
