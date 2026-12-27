"""Pacote local de inferência. Carregue apenas artefatos confiáveis."""
import hashlib
import json
import math
from pathlib import Path

import lightgbm as lgb
import numpy as np
from scipy.special import expit

FEATURES_REQUIRED = frozenset(("price", "freight_value", "prazo", "hora", "dia"))
UFS = frozenset("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
FEATURES_ALLOWED = FEATURES_REQUIRED | {f"customer_state_{uf}" for uf in UFS}

ARQUIVO = Path(__file__).with_name("modelos-v1.json")


def carregar(path=ARQUIVO):
    raw = path.read_bytes()
    bundle = json.loads(raw)
    if not isinstance(bundle, dict) or type(bundle.get("schema")) is not int or bundle["schema"] != 1:
        raise ValueError("Versão de esquema incompatível")
    models = {}
    for key in ("atraso", "nota_baixa"):
        item = bundle.get(key)
        if not isinstance(item, dict) or not isinstance(item.get("tree"), str) or not item["tree"].strip():
            raise ValueError(f"Árvore ausente ou inválida em {key}")
        slope, offset = item.get("slope"), item.get("offset")
        if any(type(value) not in (int, float) or not math.isfinite(value)
               for value in (slope, offset)):
            raise ValueError(f"Calibração inválida em {key}")
        tree = lgb.Booster(model_str=item["tree"])
        columns = tree.feature_name()
        if (not FEATURES_REQUIRED <= set(columns) <= FEATURES_ALLOWED
                or len(columns) != len(set(columns))):
            raise ValueError(f"Atributos incompatíveis com a API em {key}")
        models[key] = (tree, slope, offset)
    return "v1-" + hashlib.sha256(raw).hexdigest()[:12], models


def prever(model, values):
    tree, slope, offset = model
    raw = tree.predict(values, raw_score=True, num_threads=1)
    return expit(slope * raw + offset)


def exportar(path, destino=ARQUIVO):
    from calibracao import evaluate
    from previsao import prepare, features

    data, _ = prepare(path)
    bundle = {"schema": 1}
    checks = {}

    def capture(key, tree, platt, test):
        calibrated = key == "nota_baixa"
        bundle[key] = dict(tree=tree.model_to_string(),
                           slope=float(platt.coef_[0, 0]) if calibrated else 1.,
                           offset=float(platt.intercept_[0]) if calibrated else 0.)
        x = features(test).reindex(columns=tree.feature_name(), fill_value=0)
        raw = tree.predict(x, raw_score=True, num_threads=1)
        expected = platt.predict_proba(raw[:, None])[:, 1] if calibrated else expit(raw)
        checks[key] = (x.to_numpy(dtype=float), expected)

    for key, leaves in (("atraso", 7), ("nota_baixa", 23)):
        evaluate(data, key, leaves, capture)
    temp = destino.with_suffix(".tmp")
    temp.write_text(json.dumps(bundle, allow_nan=False))
    version, models = carregar(temp)
    for key, (values, expected) in checks.items():
        np.testing.assert_allclose(prever(models[key], values), expected, rtol=0, atol=1e-12)
    temp.replace(destino)
    print(version, {key: len(x) for key, (x, _) in checks.items()})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("zip")
    exportar(parser.parse_args().zip)
