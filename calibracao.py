"""Validação fora do tempo da calibração logística."""
import argparse
import json

import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss

from previsao import features, prepare, tree_model, windows


def periods(a):
    return (windows(a)[0], a.ge("2018-06-01") & a.lt("2018-07-01"),
            a.ge("2018-08-01") & a.lt("2018-08-16"))


def summary(y, p):
    return dict(media=float(p.mean()), brier=brier_score_loss(y, p),
                ap=average_precision_score(y, p), log_loss=log_loss(y, p))


def interval(y, p, ref, days):
    """Bootstrap pareado por dia de aprovação."""
    diff = (p-y)**2 - (ref-y)**2
    blocks = pd.Series(diff).groupby(np.asarray(days)).agg(["sum", "size"]).to_numpy()
    idx = np.random.default_rng(42).integers(len(blocks), size=(2000, len(blocks)))
    totals = blocks[idx].sum(axis=1)
    return np.percentile(totals[:, 0]/totals[:, 1], [2.5, 97.5]).tolist()


def evaluate(data, target, leaves, export=None):
    masks = periods(data.approved)
    train, cal, test = [data[m & data[target].notna()] for m in masks]
    y, v, t = [part[target].to_numpy(dtype=int) for part in (train, cal, test)]
    x = features(train)
    tree = tree_model(leaves).fit(x, y)

    def margin(part):
        frame = features(part).reindex(columns=x.columns, fill_value=0)
        return tree.booster_.predict(frame, raw_score=True, num_threads=1).reshape(-1, 1)

    platt = LogisticRegression(C=1).fit(margin(cal), v)
    if export is not None:
        export(target, tree.booster_, platt, test)
    raw = margin(test)
    p = platt.predict_proba(raw)[:, 1]
    refs = dict(original=expit(raw.ravel()), junho=np.full(len(t), v.mean()))
    ci = {k: interval(t, p, ref, test.approved.dt.normalize()) for k, ref in refs.items()}
    return dict(elegiveis=[int(m.sum()) for m in masks], n=list(map(len, (y,v,t))),
                prevalencia=[a.mean() for a in (y,v,t)], positivos=int(t.sum()),
                coef=platt.coef_[0,0], intercepto=platt.intercept_[0],
                calibrado=summary(t,p), referencias={k: summary(t,r) for k,r in refs.items()},
                ic95_delta_brier=ci, passou=all(high < 0 for _, high in ci.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zip")
    data, _ = prepare(parser.parse_args().zip)
    print(json.dumps({key: evaluate(data,key,k) for key,k in
                      [("atraso",7), ("nota_baixa",23)]}, indent=2, allow_nan=False))
