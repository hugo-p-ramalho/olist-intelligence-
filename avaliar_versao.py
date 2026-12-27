"""Avalia os artefatos já publicados em uma janela posterior."""
import argparse
import json

from scipy.special import expit
from sklearn.metrics import brier_score_loss, average_precision_score

from modelos import carregar, prever
from previsao import features, prepare


def evaluate(data, start="2018-08-16", end="2018-09-01"):
    version, models = carregar()
    candidate = data[data.approved.ge(start) & data.approved.lt(end)]
    results = {}
    for target, model in models.items():
        labeled = candidate[candidate[target].notna()]
        y = labeled[target].astype(int)
        if y.nunique() < 2:
            raise ValueError(f"A janela não contém as duas classes para {target}")
        columns = model[0].feature_name()
        x = features(labeled).reindex(columns=columns, fill_value=0)
        pred = prever(model, x)
        raw = expit(model[0].predict(x, num_threads=1, raw_score=True))
        results[target] = {
            "elegiveis": len(candidate), "rotulados": len(y), "positivos": int(y.sum()),
            "cobertura_rotulos": len(y) / len(candidate),
            "brier_publicado": brier_score_loss(y, pred), "brier_original": brier_score_loss(y, raw),
            "ap_publicado": average_precision_score(y, pred),
        }
    return dict(versao=version, inicio_inclusivo=start, fim_exclusivo=end, alvos=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("zip")
    args = cli.parse_args()
    data, _ = prepare(args.zip)
    print(json.dumps(evaluate(data), indent=2))
