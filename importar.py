"""Converte um CSV de entregas em agregados compatíveis com o painel."""
import argparse
import csv
import json
from pathlib import Path

import pandas as pd

from painel_dados import aggregate_sales

FIELDS = dict(pedido="order_id", cliente="customer_unique_id", uf="customer_state",
              compra="order_purchase_timestamp", aprovacao="order_approved_at",
              entrega="order_delivered_customer_date", promessa="order_estimated_delivery_date",
              mercadorias_centavos="price", frete_centavos="freight_value")
STATES = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())


def import_csv(path, mapping=None, delimiter=","):
    columns = dict(FIELDS)
    if mapping is not None:
        if not isinstance(mapping, dict) or set(mapping) - FIELDS.keys():
            raise ValueError("Mapeie apenas campos do contrato")
        if any(not isinstance(value, str) or not value for value in mapping.values()):
            raise ValueError("Informe nomes de colunas")
    sources = {k: (mapping or {}).get(k, k) for k in columns}
    if len(set(sources.values())) != len(columns):
        raise ValueError("Cada campo exige uma coluna distinta")
    selected = []
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, delimiter=delimiter, strict=True)
        header = next(reader, [])
        if len(set(header)) != len(header) or any(not name.strip() for name in header):
            raise ValueError("Cabeçalhos vazios ou duplicados")
        if set(sources.values()) - set(header):
            raise ValueError("CSV vazio ou faltam colunas do contrato")
        indices = [header.index(column) for column in sources.values()]
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"Quantidade incorreta de campos na linha {reader.line_num}")
            selected.append([row[i] for i in indices])
    if not selected:
        raise ValueError("CSV vazio")
    sales = pd.DataFrame(selected, columns=list(columns.values()))
    for name in ("order_id", "customer_unique_id"):
        sales[name] = sales[name].str.strip()
    if sales.apply(lambda col: col.str.strip().eq("").any()).any() or not sales.order_id.is_unique:
        raise ValueError("Campos vazios ou pedidos duplicados")
    if not sales.customer_state.isin(STATES).all():
        raise ValueError("UF inválida")
    for name in ("price", "freight_value"):
        if not sales[name].str.fullmatch(r"[0-9]{1,12}").all():
            raise ValueError("Valores devem ser inteiros não negativos em centavos")
        sales[name] = sales[name].astype("int64")
    purchase = pd.to_datetime(sales.order_purchase_timestamp, format="%Y-%m-%d", errors="raise")
    sales.order_purchase_timestamp = purchase.dt.strftime("%Y-%m-%d")
    for name in ("order_approved_at", "order_delivered_customer_date", "order_estimated_delivery_date"):
        sales[name] = pd.to_datetime(sales[name], format="%Y-%m-%d", errors="raise")
    if (sales.order_approved_at.lt(purchase)
            | sales.order_delivered_customer_date.lt(sales.order_approved_at)
            | sales.order_estimated_delivery_date.lt(sales.order_approved_at)).any():
        raise ValueError("Datas inconsistentes")
    return aggregate_sales(sales)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    parser.add_argument("--mapa", type=Path)
    parser.add_argument("--separador", default=",")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args()
    result = import_csv(args.csv, json.loads(args.mapa.read_text()) if args.mapa else None,
                        args.separador)
    with args.saida.open("x", encoding="utf-8") as output:
        json.dump(result, output, allow_nan=False)
