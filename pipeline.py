"""Diagnóstico retrospectivo de entregas por região."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd


def integrate(orders, customers):
    for frame, key in [(orders, "order_id"), (customers, "customer_id")]:
        if frame[key].isna().any() or not frame[key].is_unique:
            raise ValueError(f"Chave ausente ou duplicada: {key}")
    data = orders.merge(customers, on="customer_id", how="left", validate="many_to_one")
    if data.customer_state.isna().any() or len(data) != len(orders):
        raise ValueError("Pedido sem UF ou divergência na junção")
    return data


def evaluate(data, start, end):
    if start >= end:
        raise ValueError("Intervalo inválido")
    approved = pd.to_datetime(data.order_approved_at)
    due = pd.to_datetime(data.order_estimated_delivery_date).dt.normalize()
    delivered = pd.to_datetime(data.order_delivered_customer_date)
    valid = (data.order_status.eq("delivered") & delivered.ge(approved)
             & due.ge(approved.dt.normalize()))
    late = delivered.dt.normalize().gt(due)
    train = valid & due.lt(start) & delivered.lt(start)
    test = valid & approved.ge(start) & approved.lt(end)
    if not train.any() or not test.any():
        raise ValueError("Treino ou avaliação vazios")
    region = data.customer_state
    mean = late[train].mean()
    rates = late[train].groupby(region[train]).mean()
    prediction = region[test].map(rates).fillna(mean)
    actual = late[test].astype(float)
    return dict(pedidos=len(data), elegiveis=int(valid.sum()),
                atrasados=int((late & valid).sum()), treino=int(train.sum()),
                avaliacao=len(actual), taxa_treino=mean, taxa_avaliacao=actual.mean(),
                brier_global=((actual - mean) ** 2).mean(),
                brier_uf=((actual - prediction) ** 2).mean())


def run(path, start, end):
    with ZipFile(path) as archive:
        def read(name, columns):
            with archive.open(f"olist_{name}_dataset.csv") as source:
                return pd.read_csv(source, usecols=columns.split(), dtype=str)

        orders = read("orders", "order_id customer_id order_status order_approved_at "
                      "order_estimated_delivery_date order_delivered_customer_date")
        customers = read("customers", "customer_id customer_state")
    return evaluate(integrate(orders, customers), pd.Timestamp(start), pd.Timestamp(end))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip", type=Path)
    parser.add_argument("--inicio", default="2018-05-01")
    parser.add_argument("--fim", default="2018-07-01")
    args = parser.parse_args()
    print(json.dumps(run(args.zip, args.inicio, args.fim), indent=2, allow_nan=False))
