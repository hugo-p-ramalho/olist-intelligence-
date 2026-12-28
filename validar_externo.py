"""Avalia a API local em um histórico externo sem exportar registros."""
import argparse
import csv
from datetime import date, timedelta
import json
from pathlib import Path

from fastapi import Response
from sklearn.metrics import average_precision_score, brier_score_loss

from api import Pedido, VERSAO, prever_pedido

INPUTS = tuple(Pedido.model_fields)
LABELS = {"atraso": "atraso_original", "nota_baixa": "nota_baixa_calibrada"}


def evaluate(path, observed_until):
    scores = {name: ([], []) for name in LABELS}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = reader.fieldnames or []
        required = {"id", *INPUTS, *LABELS}
        if len(set(fields)) != len(fields) or set(fields) != required:
            raise ValueError("Cabeçalho incompatível com o contrato")
        for row in reader:
            line = reader.line_num
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Linha {line}: número de campos inválido")
            order_id = row["id"].strip()
            if not order_id or order_id in seen:
                raise ValueError(f"Linha {line}: ID vazio ou repetido")
            seen.add(order_id)
            inputs = {name: row[name] for name in INPUTS}
            try:
                for name in ("mercadorias_centavos", "frete_centavos"):
                    inputs[name] = int(inputs[name])
                order = Pedido(**inputs)
            except ValueError as exc:
                raise ValueError(f"Linha {line}: dados do pedido inválidos") from exc
            if order.aprovacao.date() + timedelta(days=30) > observed_until:
                raise ValueError(f"Linha {line}: janela de 30 dias ainda não encerrada")
            if any(row[label] not in ("", "0", "1") for label in LABELS):
                raise ValueError(f"Linha {line}: rótulo deve ser 0, 1 ou vazio")
            result = prever_pedido(order, Response())
            for label, field in LABELS.items():
                if row[label]:
                    observed, predictions = scores[label]
                    observed.append(int(row[label]))
                    predictions.append(getattr(result, field))
    if not seen:
        raise ValueError("Nenhum pedido para avaliar")

    def summarize(observed, predictions):
        n = len(observed)
        return dict(rotulados=n, cobertura=n/len(seen), positivos=sum(observed),
                    brier=brier_score_loss(observed, predictions) if n else None,
                    ap=average_precision_score(observed, predictions)
                    if len(set(observed)) == 2 else None)

    return dict(versao=VERSAO, pedidos=len(seen), observados_ate=observed_until.isoformat(),
                alvos={name: summarize(*values) for name, values in scores.items()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("csv", type=Path)
    cli.add_argument("--observados-ate", required=True, type=date.fromisoformat)
    args = cli.parse_args()
    print(json.dumps(evaluate(args.csv, args.observados_ate), indent=2, allow_nan=False))
