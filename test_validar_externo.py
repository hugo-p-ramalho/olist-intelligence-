from datetime import date
from pathlib import Path
import unittest

from validar_externo import evaluate


class ExternalEvaluationTest(unittest.TestCase):
    def test_synthetic_contract_and_missing_labels(self):
        path = Path(__file__).parent / "exemplos/validacao-externa.csv"
        report = evaluate(path, date(2025, 3, 1))
        self.assertEqual(report["pedidos"], 3)
        self.assertEqual(report["alvos"]["atraso"]["rotulados"], 3)
        self.assertEqual(report["alvos"]["nota_baixa"]["rotulados"], 2)
        self.assertIn("brier", report["alvos"]["nota_baixa"])
        with self.assertRaisesRegex(ValueError, "janela de 30 dias"):
            evaluate(path, date(2025, 1, 31))
