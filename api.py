"""API local para avaliação experimental de pedidos."""
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from datetime import date
from threading import Lock
from typing import Literal

import numpy as np
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime, model_validator

from modelos import carregar, prever

VERSAO, MODELOS = carregar()
LOCK = Lock()
UF = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
app = FastAPI(title="Olist Intelligence", version="1.0.0",
              description="Experimento local. Não automatize decisões com estas estimativas.")


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {
        "mercadorias_centavos": 12990, "frete_centavos": 1590, "uf": "SP",
        "aprovacao": "2018-08-01T14:30:00", "promessa": "2018-08-13"}})
    mercadorias_centavos: int = Field(strict=True, ge=0, le=2**53-1)
    frete_centavos: int = Field(strict=True, ge=0, le=2**53-1)
    uf: str = Field(pattern="^(" + "|".join(UF) + ")$")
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
    atraso_original: float = Field(ge=0, le=1)
    nota_baixa_calibrada: float = Field(ge=0, le=1)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in exc.errors()]})


@app.get("/health")
def status():
    return {"status": "ok", "versao": VERSAO}


@app.post("/v1/previsoes", response_model=Resultado)
def prever_pedido(pedido: Pedido):
    """Atraso entre entregas e nota 1–2 entre respostas observadas em 30 dias."""
    with LOCK:
        risks = {k: float(prever(m, pedido.vetor(m[0].feature_name()))[0])
                 for k, m in MODELOS.items()}
    return Resultado(versao=VERSAO, uso="experimental", atraso_original=risks["atraso"],
                     nota_baixa_calibrada=risks["nota_baixa"])

app.mount("/painel", StaticFiles(directory=Path(__file__).with_name("painel"), html=True), name="painel")
