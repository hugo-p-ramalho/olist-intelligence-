"""Gera somente agregados comerciais e logísticos."""
import json
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

from comercial import load, rfm


def build(path):
    orders = load(path)
    with ZipFile(path) as z, z.open("olist_orders_dataset.csv") as f:
        dates = pd.read_csv(f, index_col="order_id", usecols=[
            "order_id", "order_approved_at", "order_delivered_customer_date",
            "order_estimated_delivery_date"]).apply(pd.to_datetime)
    sales = orders[orders.order_status.eq("delivered")].join(dates, validate="one_to_one")
    return aggregate_sales(sales)


def aggregate_sales(sales):
    approved = sales.order_approved_at
    delivered = sales.order_delivered_customer_date
    due = sales.order_estimated_delivery_date.dt.normalize()
    valid = delivered.ge(approved) & due.ge(approved.dt.normalize())
    rows = sales.assign(mes=sales.order_purchase_timestamp.str[:7], uf=sales.customer_state,
                        elegiveis=valid, atrasos=valid & delivered.dt.normalize().gt(due))
    grouped = rows.groupby(["mes", "uf"], as_index=False).agg(
        pedidos=("price","size"), valor=("price","sum"), frete=("freight_value","sum"),
        base=("elegiveis","sum"), atrasos=("atrasos","sum"))
    clients = rfm(sales)
    groups = clients.groupby(clients.frequency.gt(1)).agg(
        clientes=("days","size"), mediana=("value","median"), dias=("days","median"))
    return dict(series=grouped.to_dict("records"), segmentos=[
        {**row.to_dict(), "recorrente": bool(key)} for key, row in groups.iterrows()])


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("zip")
    Path(__file__).with_name("painel").joinpath("dados.json").write_text(
        json.dumps(build(parser.parse_args().zip), allow_nan=False))
