"""Experimento temporal com acompanhamento fixo de 30 dias."""
import argparse
import json
from zipfile import ZipFile

import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, precision_recall_curve,
                             precision_score, recall_score, f1_score, roc_auc_score)
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits

from comercial import load


def first_review(reviews):
    return (reviews.sort_values(["review_answer_timestamp", "review_id"])
            .drop_duplicates("order_id").set_index("order_id"))


def prepare(path):
    data = load(path)
    with ZipFile(path) as archive:
        with archive.open("olist_orders_dataset.csv") as f:
            dates = pd.read_csv(f, index_col="order_id", usecols=[
                "order_id", "order_approved_at", "order_estimated_delivery_date",
                "order_delivered_customer_date"])
        with archive.open("olist_order_reviews_dataset.csv") as f:
            reviews = pd.read_csv(f, usecols=["order_id", "review_id", "review_score",
                                              "review_answer_timestamp"])
    data = data.join(dates).join(first_review(reviews))
    a = pd.to_datetime(data.order_approved_at)
    due = pd.to_datetime(data.order_estimated_delivery_date).dt.normalize()
    delivered = pd.to_datetime(data.order_delivered_customer_date)
    answered = pd.to_datetime(data.review_answer_timestamp)
    end = a + pd.Timedelta(days=30)
    data["approved"] = a
    data["prazo"] = (due - a.dt.normalize()).dt.days
    data["dia"] = a.dt.dayofweek
    data["hora"] = a.dt.hour
    data["atraso"] = (delivered.dt.normalize() > due).where(
        data.order_status.eq("delivered") & delivered.between(a, end))
    data["nota_baixa"] = data.review_score.le(2).where(
        answered.between(a, end) & data.review_score.between(1, 5))
    valid = data.prazo.ge(0) & data.price.notna() & data.freight_value.notna()
    return data[valid], dict(multiplas_respostas=int(reviews.order_id.value_counts().gt(1).sum()),
                             excluidos=int((~valid).sum()))


def windows(a):
    return ((a + pd.Timedelta(days=30)) < "2018-05-01",
            a.ge("2018-05-01") & a.lt("2018-06-01"),
            a.ge("2018-07-01") & a.lt("2018-08-01"))


def threshold(y, p):
    precision, recall, cuts = precision_recall_curve(y, p)
    return cuts[np.argmax((2*precision*recall/(precision+recall+1e-15))[:-1])]


def metrics(y, p, cut):
    flag = p >= cut
    return dict(n=len(y), positivos=int(y.sum()), taxa=y.mean(), previsao_media=p.mean(),
                ap=average_precision_score(y, p), auc=roc_auc_score(y, p),
                brier=brier_score_loss(y, p), alertas=int(flag.sum()),
                precisao=precision_score(y, flag, zero_division=0),
                recall=recall_score(y, flag), f1=f1_score(y, flag))


def features(part):
    return pd.get_dummies(part[["price", "freight_value", "prazo", "hora",
                                "dia", "customer_state"]], dtype=float)


def tree_model(leaves):
    return LGBMClassifier(num_leaves=leaves, n_estimators=100,
            learning_rate=.05, random_state=42, n_jobs=1, verbosity=-1)


def experiment(data, target):
    masks = windows(data.approved)
    parts = [data[m & data[target].notna()] for m in masks]
    y, v, t = [part[target].astype(int) for part in parts]
    x = features(parts[0])
    val, test = [features(part).reindex(columns=x.columns, fill_value=0) for part in parts[1:]]
    models = {"logistica": make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))}
    for leaves in (7, 23):
        models[f"lgb_{leaves}"] = tree_model(leaves)
    probs = {"historico": np.full(len(v), y.mean())}
    for name, model in models.items():
        probs[name] = model.fit(x, y).predict_proba(val)[:, 1]
    scores = {k: average_precision_score(v, p) for k, p in probs.items()}
    best = max(scores, key=scores.get)
    cut = threshold(v, probs[best])
    base = np.full(len(t), y.mean())
    pred = base if best == "historico" else models[best].predict_proba(test)[:, 1]
    tree = max((k for k in models if k.startswith("lgb")), key=scores.get)
    booster = models[tree].booster_
    contrib = booster.predict(test, pred_contrib=True, num_threads=1)
    np.testing.assert_allclose(contrib.sum(axis=1), booster.predict(test, raw_score=True,
                               num_threads=1), atol=1e-7)
    importance = pd.Series(abs(contrib[:, :-1]).mean(axis=0), index=x.columns)
    uf = pd.DataFrame(dict(uf=parts[2].customer_state, real=t, prob=pred,
                           erro=(pred-t)**2))
    states = uf.groupby("uf").agg(n=("real","size"), taxa=("real","mean"),
                                  media=("prob","mean"), brier=("erro","mean"))
    rng = np.random.default_rng(42)
    delta = (pred-t.to_numpy())**2 - (base-t.to_numpy())**2
    interval = np.percentile([rng.choice(delta, len(t)).mean() for _ in range(500)], [2.5,97.5])
    return dict(disponiveis=[int(m.sum()) for m in masks], rotulados=list(map(len, parts)),
                ap_validacao=scores, escolhido=best, limiar=cut, teste=metrics(t, pred, cut),
                referencia=metrics(t, base, y.mean()), ic95_delta_brier=interval.tolist(),
                arvore_shap=tree, shap=importance.nlargest(6).to_dict(), uf=states.to_dict("index"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip")
    with threadpool_limits(limits=1):
        frame, audit = prepare(parser.parse_args().zip)
        print(json.dumps(dict(auditoria=audit, atraso=experiment(frame, "atraso"),
                              nota_baixa=experiment(frame, "nota_baixa")), indent=2, allow_nan=False))
