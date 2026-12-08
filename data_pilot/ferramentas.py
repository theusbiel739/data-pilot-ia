"""Catálogo permitido, validação de argumentos e respostas baseadas nas métricas."""

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

import pandas as pd

from . import metricas as m

Metrica = Callable[[pd.DataFrame], int | Decimal | pd.Series | None]
Formatador = Callable[[Any], str]


def formatar_ranking(valores: pd.Series) -> str:
    if valores.empty:
        return "Sem pedidos concluídos para montar o ranking."
    return "\n".join(
        f"{posicao}. {nome} — {m.moeda(int(valor))}"
        for posicao, (nome, valor) in enumerate(valores.items(), 1)
    )


def melhor_categoria(dados: pd.DataFrame) -> pd.Series:
    valores = m.ranking(dados, "categoria").drop("Não informado", errors="ignore")
    return valores[valores.eq(valores.iloc[0])] if not valores.empty else valores


def top_cidades(dados: pd.DataFrame) -> pd.Series:
    return m.ranking(dados, "cidade").drop("Não informado", errors="ignore").head(5)


CATALOGO: dict[str, tuple[str, Metrica, Formatador]] = {
    "receita_total": ("Faturamento total dos pedidos concluídos", m.receita_total, m.moeda),
    "pedidos_concluidos": ("Número de pedidos distintos concluídos", m.pedidos_concluidos, m.numero),
    "ticket_medio": ("Ticket médio por pedido concluído", m.ticket_medio, m.moeda),
    "clientes_unicos": ("Clientes únicos identificados com pedido concluído", m.clientes_unicos, m.numero),
    "taxa_cancelamento": ("Taxa de cancelamento entre pedidos concluídos e cancelados", m.taxa_cancelamento, m.percentual),
    "receita_media_cliente": ("Receita média por cliente identificado", m.receita_media_cliente, m.moeda),
    "melhor_categoria": ("Categoria com maior faturamento, incluindo empates", melhor_categoria, formatar_ranking),
    "top_cidades": ("Cinco cidades com maior faturamento", top_cidades, formatar_ranking),
}


def definicoes(categorias: list[str]) -> list[dict[str, Any]]:
    propriedades = {
        "inicio": {"type": "string", "format": "date", "description": "Data inicial inclusiva (AAAA-MM-DD)."},
        "fim": {"type": "string", "format": "date", "description": "Data final inclusiva (AAAA-MM-DD)."},
        "categorias": {"type": "array", "items": {"type": "string", "enum": categorias}},
    }
    return [
        {
            "type": "function",
            "function": {
                "name": nome,
                "description": descricao,
                "parameters": {
                    "type": "object", "properties": propriedades, "additionalProperties": False,
                },
            },
        }
        for nome, (descricao, _, _) in CATALOGO.items()
    ]


def _data_argumento(argumentos: dict[str, Any], campo: str) -> date | None:
    if campo not in argumentos:
        return None
    valor = argumentos[campo]
    if not isinstance(valor, str):
        raise ValueError(f"{campo} deve usar o formato AAAA-MM-DD.")
    parsed = date.fromisoformat(valor)
    if valor != parsed.isoformat() or not 1678 <= parsed.year <= 2261:
        raise ValueError(f"{campo} deve usar AAAA-MM-DD com ano entre 1678 e 2261.")
    return parsed


def validar(argumentos: Any, categorias: list[str]) -> m.Filtros:
    if not isinstance(argumentos, dict) or argumentos.keys() - {"inicio", "fim", "categorias"}:
        raise ValueError("Argumentos desconhecidos ou inválidos.")
    inicio, fim = (_data_argumento(argumentos, campo) for campo in ("inicio", "fim"))
    if inicio and fim and inicio > fim:
        raise ValueError("A data inicial precisa ser anterior ou igual à final.")
    escolhidas = argumentos.get("categorias", [])
    if not isinstance(escolhidas, list) or any(
        not isinstance(item, str) or item not in categorias for item in escolhidas
    ):
        raise ValueError("Selecione categorias presentes na base.")
    return m.Filtros(inicio, fim, tuple(sorted(set(escolhidas))))


def executar(nome: str, dados: pd.DataFrame, filtros: m.Filtros) -> str:
    if nome not in CATALOGO:
        raise ValueError("Ferramenta desconhecida.")
    descricao, calcular, formatar = CATALOGO[nome]
    recorte = m.filtrar(dados, filtros)
    inicio = filtros.inicio.strftime("%d/%m/%Y") if filtros.inicio else None
    fim = filtros.fim.strftime("%d/%m/%Y") if filtros.fim else None
    if inicio and fim:
        periodo = f"{inicio} a {fim}"
    elif inicio:
        periodo = f"a partir de {inicio}"
    elif fim:
        periodo = f"até {fim}"
    else:
        periodo = "período completo"
    categorias = ", ".join(filtros.categorias) or "todas as categorias"
    valor = calcular(recorte)
    resultado = formatar(valor) if valor is not None else "Sem pedidos elegíveis para este cálculo."
    return f"**{descricao}**\n\n{resultado}\n\n_{periodo} · {categorias}_"
