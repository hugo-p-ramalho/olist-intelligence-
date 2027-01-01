"""API local para avaliação experimental de pedidos."""
import os
from hmac import compare_digest
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from datetime import date
from threading import Lock
from typing import Literal

import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Response, Security
from fastapi.security import APIKeyHeader
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, ValidationError, model_validator

from modelos import UFS, carregar, prever

VERSAO, MODELOS = carregar(Path(path)) if (path := os.getenv("OLIST_MODEL_PATH")) else carregar()
LOCK = Lock()
UF = sorted(UFS)
UF_PATTERN = "^(" + "|".join(UF) + ")$"
app = FastAPI(title="Olist Intelligence", version="1.0.0",
              description="Experimento local. Não automatize decisões com estas estimativas.")


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {
        "mercadorias_centavos": 12990, "frete_centavos": 1590, "uf": "SP",
        "aprovacao": "2018-08-01T14:30:00", "promessa": "2018-08-13"}})
    mercadorias_centavos: int = Field(strict=True, ge=0, le=2**53-1)
    frete_centavos: int = Field(strict=True, ge=0, le=2**53-1)
    uf: str = Field(pattern=UF_PATTERN)
    aprovacao: NaiveDatetime = Field(description="Horário local sem fuso")
    promessa: date

    @model_validator(mode="before")
    @classmethod
    def datas_iso(cls, data):
        if isinstance(data, dict):
            for field, size in (("aprovacao", 19), ("promessa", 10)):
                value = data.get(field)
                if not isinstance(value, str) or len(value) != size or value[4] != "-":
                    raise ValueError("Use AAAA-MM-DD e AAAA-MM-DDTHH:MM:SS")
        return data

    @model_validator(mode="after")
    def validar(self):
        if self.promessa < self.aprovacao.date():
            raise ValueError("Promessa anterior à aprovação")
        return self

    def vetor(self, columns):
        values = dict(price=self.mercadorias_centavos, freight_value=self.frete_centavos,
                      prazo=(self.promessa-self.aprovacao.date()).days,
                      hora=self.aprovacao.hour, dia=self.aprovacao.weekday())
        values["customer_state_" + self.uf] = 1
        return np.array([[values[c] if not c.startswith("customer_state_")
                          else values.get(c, 0) for c in columns]], dtype=float)


class Resultado(BaseModel):
    versao: str
    uso: Literal["experimental"]
    atraso_original: float = Field(ge=0, le=1, description="Risco entre pedidos com entrega observada em até 30 dias")
    nota_baixa_calibrada: float = Field(ge=0, le=1, description="Risco de nota 1–2 entre pedidos com primeira resposta observada em até 30 dias")


class SerieMensal(BaseModel):
    mes: str = Field(pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$")
    uf: str = Field(pattern=UF_PATTERN)
    pedidos: int = Field(ge=0)
    valor: float = Field(ge=0, allow_inf_nan=False)
    frete: float = Field(ge=0, allow_inf_nan=False)
    base: int = Field(ge=0)
    atrasos: int = Field(ge=0)

    @model_validator(mode="after")
    def validar_contagens(self):
        if not self.atrasos <= self.base <= self.pedidos:
            raise ValueError("Contagens mensais inconsistentes")
        return self


class SegmentoCliente(BaseModel):
    clientes: int = Field(ge=0)
    mediana: float = Field(ge=0, allow_inf_nan=False)
    dias: float = Field(ge=0, allow_inf_nan=False)
    recorrente: bool | None = None


class DadosPainel(BaseModel):
    series: list[SerieMensal]
    segmentos: list[SegmentoCliente]

    @model_validator(mode="after")
    def validar_chaves_mensais(self):
        if len({(row.mes, row.uf) for row in self.series}) != len(self.series):
            raise ValueError("Mês e UF repetidos na série")
        return self


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]})


@app.get("/health")
def status():
    return {"status": "ok", "versao": VERSAO}


KEY = os.getenv("OLIST_API_KEY", "").encode()
KEY_HEADER = APIKeyHeader(name="X-API-Key", auto_error=False)
if os.getenv("OLIST_REQUIRE_KEY") == "1" and not KEY:
    raise RuntimeError("Defina OLIST_API_KEY para iniciar a API protegida")


def authorize(key=Security(KEY_HEADER)):
    if KEY and not compare_digest((key or "").encode(), KEY):
        raise HTTPException(status_code=401, detail="Chave da API ausente ou inválida")


@app.post("/v1/previsoes", response_model=Resultado, dependencies=[Depends(authorize)])
def prever_pedido(pedido: Pedido, response: Response):
    """Atraso entre entregas e nota 1–2 entre respostas observadas em 30 dias."""
    response.headers["Cache-Control"] = "no-store"
    with LOCK:
        risks = {k: float(prever(m, pedido.vetor(m[0].feature_name()))[0])
                 for k, m in MODELOS.items()}
    return Resultado(versao=VERSAO, uso="experimental", atraso_original=risks["atraso"],
                     nota_baixa_calibrada=risks["nota_baixa"])

@app.get("/painel/dados.json", include_in_schema=False)
def dados_painel(response: Response):
    response.headers["Cache-Control"] = "no-store"
    default = Path(__file__).with_name("painel") / "dados.json"
    source = Path(os.getenv("OLIST_PANEL_DATA", str(default)))
    try:
        data = DadosPainel.model_validate_json(source.read_bytes()).model_dump(exclude_none=True)
    except (OSError, ValidationError):
        raise HTTPException(status_code=503, detail="Dados do painel indisponíveis",
                            headers={"Cache-Control": "no-store"}) from None
    data["fonte"] = "Dados próprios" if source != default else "Brazilian E-Commerce Public Dataset by Olist · CC BY-NC-SA 4.0"
    return data


app.mount("/painel", StaticFiles(directory=Path(__file__).with_name("painel"), html=True), name="painel")
