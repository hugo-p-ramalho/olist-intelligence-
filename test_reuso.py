import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.request import HTTPRedirectHandler

from exemplos.cliente_api import prever_pedido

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

    def test_malformed_csv(self):
        sample = Path(__file__).parent / "exemplos/entregas.csv"
        header, row, *_ = sample.read_text().splitlines()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            for fields in (row + ",extra", row.rsplit(",", 1)[0]):
                path.write_text(header + "\n" + fields + "\n")
                with self.assertRaisesRegex(ValueError, "Quantidade incorreta"):
                    import_csv(path)
            path.write_text(header + ",pedido\n" + row + ",extra\n")
            with self.assertRaisesRegex(ValueError, "duplicados"):
                import_csv(path)

    def test_identifier_padding_is_normalized(self):
        sample = Path(__file__).parent / "exemplos/entregas.csv"
        expected = import_csv(sample)
        header, first, second = sample.read_text().splitlines()
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            padded = first.replace("001,c01,", " 001 , c01 ,", 1)
            path.write_text(f"{header}\n{padded}\n{second}\n")
            self.assertEqual(import_csv(path), expected)
            path.write_text(f"{header}\n{first}\n{padded}\n")
            with self.assertRaisesRegex(ValueError, "duplicados"):
                import_csv(path)

    def test_api_key_is_not_copied_to_redirect(self):
        with patch("exemplos.cliente_api.urlopen") as opener:
            opener.return_value.__enter__.return_value.read.return_value = b"{}"
            prever_pedido("http://127.0.0.1", EX, "test-key")
            request = opener.call_args.args[0]
            self.assertEqual(request.get_header("X-api-key"), "test-key")
            redirected = HTTPRedirectHandler().redirect_request(
                request, None, 302, "Found", {}, "https://example.com"
            )
            self.assertIsNone(redirected.get_header("X-api-key"))

    def test_key(self):
        with patch.object(api, "KEY", b"test-key"), TestClient(api.app) as client:
            for headers in ({}, {"X-API-Key": "incorrect"}):
                self.assertEqual(client.post("/v1/previsoes", json=EX, headers=headers).status_code, 401)
            self.assertEqual(client.post("/v1/previsoes", json=EX,
                                         headers={"X-API-Key": "test-key"}).status_code, 200)

    def test_panel_validates_custom_data_and_exposes_only_aggregates(self):
        sample = Path(__file__).parent / "exemplos/entregas.csv"
        data = import_csv(sample)
        data["serie_interna"] = ["identificador privado"]
        data["series"][0]["campo_interno"] = "identificador privado"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "agregados.json"
            with patch.dict("os.environ", {"OLIST_PANEL_DATA": str(path)}), TestClient(api.app) as client:
                endpoint = "/painel/dados.json"
                self.assertEqual(client.get(endpoint).status_code, 503)
                path.write_text(json.dumps(data))
                response = client.get(endpoint)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["fonte"], "Dados próprios")
                self.assertNotIn("identificador privado", response.text)
                data["series"].append(dict(data["series"][0]))
                path.write_text(json.dumps(data))
                self.assertEqual(client.get(endpoint).status_code, 503)
                data["series"].pop()
                for field, invalid in (("uf", "UF inválida"), ("mes", "2025-13"),
                                       ("base", 5), ("valor", float("inf"))):
                    original = data["series"][0][field]
                    data["series"][0][field] = invalid
                    path.write_text(json.dumps(data))
                    response = client.get(endpoint)
                    self.assertEqual(response.status_code, 503)
                    self.assertEqual(response.headers["cache-control"], "no-store")
                    self.assertNotIn(str(path), response.text)
                    data["series"][0][field] = original
