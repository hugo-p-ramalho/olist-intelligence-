"""Análise retrospectiva de vendas e segmentação RFM."""
import argparse
import json
from itertools import combinations
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from pipeline import integrate


def aggregate(rows, sequence, amounts):
    keys = ["order_id", sequence]
    if rows.isna().any().any() or rows.duplicated(keys).any():
        raise ValueError("Detalhe incompleto ou chave repetida")
    cents = rows[amounts].astype(float) * 100
    if not np.allclose(cents, cents.round(), rtol=0):
        raise ValueError("Valor com fração de centavo")
    return cents.round().astype("int64").groupby(rows.order_id).sum()


def load(path):
    with ZipFile(path) as archive:
        def read(table, cols):
            with archive.open(f"olist_{table}_dataset.csv") as source:
                return pd.read_csv(source, usecols=cols.split(), dtype=str)

        orders = integrate(
            read("orders", "order_id customer_id order_status order_purchase_timestamp"),
            read("customers", "customer_id customer_unique_id customer_state")
        ).set_index("order_id")
        items = aggregate(read("order_items", "order_id order_item_id price freight_value"),
                          "order_item_id", ["price", "freight_value"])
        paid = aggregate(read("order_payments", "order_id payment_sequential payment_value"),
                         "payment_sequential", ["payment_value"])
    for detail in (items, paid):
        if not detail.index.isin(orders.index).all():
            raise ValueError("Detalhe sem pedido")
        orders = orders.join(detail, validate="one_to_one")
        if not orders[detail.columns].sum().eq(detail.sum()).all():
            raise ValueError("Total divergente após junção")
    return orders


def rfm(sales):
    dates = pd.to_datetime(sales.order_purchase_timestamp, errors="raise").dt.normalize()
    if dates.isna().any() or sales.customer_unique_id.isna().any() or sales.price.isna().any():
        raise ValueError("Venda incompleta")
    clients = sales.assign(date=dates).groupby("customer_unique_id").agg(
        last=("date", "max"), frequency=("price", "size"), value=("price", "sum"))
    clients["days"] = (dates.max() - clients.pop("last")).dt.days + 1
    clients["value"] /= 100
    return clients


@threadpool_limits.wrap(limits=1)
def segment(clients):
    x = StandardScaler().fit_transform(np.log1p(clients))
    scores, labels = {}, {}
    for k in range(2, 6):
        runs = [KMeans(k, n_init=5, random_state=s).fit_predict(x) for s in range(3)]
        labels[k] = runs[0]
        scores[k] = dict(
            silhueta=round(silhouette_score(x, runs[0], sample_size=2000, random_state=42), 4),
            ari_min=round(min(adjusted_rand_score(a, b) for a, b in combinations(runs, 2)), 4))
    best = max(scores, key=lambda k: scores[k]["silhueta"])
    profile = clients.groupby(labels[best]).agg(
        clientes=("days", "size"), dias_mediana=("days", "median"),
        pedidos_media=("frequency", "mean"), gasto_mediano=("value", "median"))
    return dict(k=best, ari_recompra=adjusted_rand_score(clients.frequency.gt(1), labels[best]), candidatos=scores, grupos=profile.round(2).to_dict("records"))


def repeat90(sales):
    days = pd.to_datetime(sales.order_purchase_timestamp).dt.normalize()
    elapsed = (days - days.groupby(sales.customer_unique_id).transform("min")).dt.days
    eligible = (days - pd.to_timedelta(elapsed, unit="D")) <= days.max() - pd.Timedelta(days=90)
    ids = sales.customer_unique_id
    return dict(elegiveis=ids[eligible].nunique(),
                recompra=ids[eligible & elapsed.between(1, 90)].nunique())


def report(orders):
    sales = orders.loc[orders.order_status.eq("delivered")]
    clients = rfm(sales)
    diff = sales.payment_value - sales.price - sales.freight_value
    monthly = sales.groupby(sales.order_purchase_timestamp.str[:7]).price.agg(["size", "sum"])
    return dict(pedidos=len(orders), entregues=len(sales), clientes=len(clients),
                recorrentes=int(clients.frequency.gt(1).sum()),
                mercadorias=sales.price.sum()/100, frete=sales.freight_value.sum()/100,
                ticket=round(sales.price.mean()/100, 2),
                sem_pagamento=int(diff.isna().sum()), divergentes=int(diff.abs().gt(0).sum()),
                diferenca_liquida=diff.sum()/100, janela90=repeat90(sales), segmentos=segment(clients),
                mensal=monthly.rename(columns={"size":"pedidos","sum":"centavos"}).to_dict("index"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip")
    print(json.dumps(report(load(parser.parse_args().zip)), indent=2, allow_nan=False))
