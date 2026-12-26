import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
import api
from importar import import_csv
from test_api import EX


class TestReuso(unittest.TestCase):
    def test_mapping_and_duplicate(self):
        sample = Path(__file__).parent / "exemplos/entregas.csv"
        expected = import_csv(sample)
        self.assertEqual(sum(row["atrasos"] for row in expected["series"]), 1)
        self.assertTrue(expected["segmentos"][0]["recorrente"])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "custom.csv"
            content = sample.read_text().replace("pedido,", "id_externo,", 1)
            path.write_text(content)
            self.assertEqual(import_csv(path, {"pedido": "id_externo"}), expected)
            path.write_text(content + content.splitlines()[1] + "\n")
            with self.assertRaisesRegex(ValueError, "duplicados"):
                import_csv(path, {"pedido": "id_externo"})

    def test_key(self):
        with patch.object(api, "KEY", b"test-key"), TestClient(api.app) as client:
            for headers in ({}, {"X-API-Key": "incorrect"}):
                self.assertEqual(client.post("/v1/previsoes", json=EX, headers=headers).status_code, 401)
            self.assertEqual(client.post("/v1/previsoes", json=EX,
                                         headers={"X-API-Key": "test-key"}).status_code, 200)
