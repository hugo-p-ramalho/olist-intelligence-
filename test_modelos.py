import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from modelos import ARQUIVO, carregar


class ModelBundleTest(unittest.TestCase):
    def test_rejects_nonfinite_calibration_and_unknown_features(self):
        original = ARQUIVO.read_text()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "bundle.json"
            bundle = json.loads(original)
            bundle["atraso"]["slope"] = float("nan")
            path.write_text(json.dumps(bundle))
            with self.assertRaisesRegex(ValueError, "Calibração inválida"):
                carregar(path)
            bundle = json.loads(original)
            bundle["atraso"]["tree"] = bundle["atraso"]["tree"].replace(
                "feature_names=price", "feature_names=desconhecido", 1)
            path.write_text(json.dumps(bundle))
            with self.assertRaisesRegex(ValueError, "Atributos incompatíveis"):
                carregar(path)
