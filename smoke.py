"""Teste HTTP da versão distribuída. Usa somente a biblioteca padrão."""
import json
import math
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:" + str(int(os.getenv("OLIST_PORT", "8000")))


def call(path, payload=None, *, authenticated=True):
    body = None if payload is None else json.dumps(payload).encode()
    req = Request(BASE + path, data=body, headers={"Content-Type": "application/json"})
    key = os.getenv("OLIST_API_KEY") if authenticated else None
    if key:
        req.add_unredirected_header("X-API-Key", key)
    with urlopen(req, timeout=5) as response:
        return response.read()


def check(condition, msg):
    if not condition:
        raise RuntimeError(msg)


def main():
    version = "v1-9704e52ec63d"
    check(json.loads(call("/health")) == {"status":"ok", "versao":version}, "Versão ou saúde")
    check(b"app.js" in call("/painel/"), "Painel")
    check(json.loads(call("/painel/dados.json"))["series"], "Agregados")
    for path in ("app.js", "style.css"):
        check(call("/painel/" + path), path)
    order = dict(mercadorias_centavos=12990, frete_centavos=1590, uf="SP",
                 aprovacao="2018-08-01T14:30:00", promessa="2018-08-13")
    if os.getenv("OLIST_API_KEY"):
        try:
            call("/v1/previsoes", order, authenticated=False)
        except HTTPError as exc:
            check(exc.code == 401, "Autenticação retornou erro inesperado")
        else:
            raise RuntimeError("API exposta sem chave")
    result = json.loads(call("/v1/previsoes", order))
    check(result["versao"] == version and result["uso"] == "experimental", "Contrato")
    for field, expected in [("atraso_original", .06868083462240712),
                            ("nota_baixa_calibrada", .10370232745787543)]:
        check(math.isclose(result[field], expected, rel_tol=0, abs_tol=1e-10), field)
    try:
        call("/v1/previsoes", order | {"uf":"XX"})
    except HTTPError as exc:
        check(exc.code == 422, "Erro inesperado")
    else:
        raise RuntimeError("UF inválida aceita")
    print("OK", version)


if __name__ == "__main__":
    main()
