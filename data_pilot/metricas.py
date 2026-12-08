"""Recortes e indicadores compartilhados pelo painel e pelo agente."""

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

import pandas as pd


@dataclass(frozen=True)
class Filtros:
    inicio: date | None = None
    fim: date | None = None
    categorias: tuple[str, ...] = ()


def filtrar(dados: pd.DataFrame, filtros: Filtros) -> pd.DataFrame:
    mascara = pd.Series(True, index=dados.index)
    if filtros.inicio is not None:
        mascara &= dados["data"].ge(pd.Timestamp(filtros.inicio))
    if filtros.fim is not None:
        mascara &= dados["data"].le(pd.Timestamp(filtros.fim))
    if filtros.categorias:
        mascara &= dados["categoria"].isin(filtros.categorias)
    return dados.loc[mascara]


def concluidos(dados: pd.DataFrame) -> pd.DataFrame:
    return dados.loc[dados["status"].eq("Concluído")]


def receita_total(dados: pd.DataFrame) -> int:
    return sum(map(int, concluidos(dados)["receita_centavos"]))


def pedidos_concluidos(dados: pd.DataFrame) -> int:
    return concluidos(dados)["pedido_id"].nunique()


def clientes_unicos(dados: pd.DataFrame) -> int:
    clientes = concluidos(dados)["cliente"]
    return clientes[clientes.ne("Não informado")].nunique()


def ticket_medio(dados: pd.DataFrame) -> Decimal | None:
    pedidos = pedidos_concluidos(dados)
    return Decimal(receita_total(dados)) / pedidos if pedidos else None


def taxa_cancelamento(dados: pd.DataFrame) -> Decimal | None:
    elegiveis = dados.loc[dados["status"].isin(["Concluído", "Cancelado"])]
    total = elegiveis["pedido_id"].nunique()
    cancelados = elegiveis.loc[elegiveis["status"].eq("Cancelado"), "pedido_id"].nunique()
    return Decimal(cancelados) * 100 / total if total else None


def receita_media_cliente(dados: pd.DataFrame) -> Decimal | None:
    base = concluidos(dados)
    identificados = base.loc[base["cliente"].ne("Não informado")]
    clientes = identificados["cliente"].nunique()
    receita = sum(map(int, identificados["receita_centavos"]))
    return Decimal(receita) / clientes if clientes else None


def ranking(dados: pd.DataFrame, dimensao: Literal["categoria", "cidade"], limite: int | None = None) -> pd.Series:
    totais = (
        concluidos(dados).groupby(dimensao)["receita_centavos"].sum()
        .sort_index().sort_values(ascending=False, kind="stable")
    )
    return totais.head(limite) if limite is not None else totais


def numero(valor: int | Decimal, casas: int = 0) -> str:
    arredondado = Decimal(valor).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)
    return format(arredondado, f",.{casas}f").translate(str.maketrans(",.", ".,"))


def moeda(centavos: int | Decimal | None) -> str:
    return f"R$ {numero(Decimal(centavos) / 100, 2)}" if centavos is not None else "—"


def percentual(valor: Decimal | None) -> str:
    return f"{numero(valor, 2)}%" if valor is not None else "—"
