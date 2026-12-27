"""Cliente Python sem dependências externas."""
import json
import os
from urllib.request import Request, urlopen


def prever_pedido(base, pedido, chave=None):
    headers = {"Content-Type": "application/json"}
    request = Request(base.rstrip("/") + "/v1/previsoes",
                      data=json.dumps(pedido).encode(), headers=headers)
    if chave:
        request.add_unredirected_header("X-API-Key", chave)
    with urlopen(request, timeout=10) as response:
        return json.load(response)


if __name__ == "__main__":
    print(prever_pedido(os.getenv("OLIST_URL", "http://127.0.0.1:8000"),
                       dict(mercadorias_centavos=12990, frete_centavos=1590, uf="SP",
                            aprovacao="2018-08-01T14:30:00", promessa="2018-08-13"),
                       os.getenv("OLIST_API_KEY")))
