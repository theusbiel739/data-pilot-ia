"""Visualizações Plotly do mesmo recorte usado nas métricas."""

import pandas as pd
import plotly.express as px
from plotly.graph_objects import Figure

from .metricas import concluidos, ranking


def figuras(dados: pd.DataFrame, inicio: pd.Timestamp, fim: pd.Timestamp) -> tuple[Figure, Figure, Figure]:
    vendas = concluidos(dados)
    meses = pd.period_range(inicio, fim, freq="M")
    mensal = (
        vendas.groupby(vendas["data"].dt.to_period("M"))["receita_centavos"].sum()
        .reindex(meses, fill_value=0)
    )
    linha = px.area(
        x=meses.to_timestamp(), y=mensal / 100,
        labels={"x": "Mês", "y": "Receita (R$)"}, markers=True,
        color_discrete_sequence=["#0F766E"],
    )
    linha.update_xaxes(tickformat="%m/%Y")
    categorias = ranking(dados, "categoria")
    distribuicao = px.pie(
        names=categorias.index, values=categorias / 100, hole=0.58,
        color_discrete_sequence=["#0F766E", "#2563EB", "#B45309", "#7C3AED", "#64748B"],
    )
    distribuicao.update_traces(hovertemplate="%{label}<br>R$ %{value:,.2f}<extra></extra>")
    cidades = ranking(dados, "cidade").drop("Não informado", errors="ignore").head(5).iloc[::-1]
    barras = px.bar(
        x=cidades / 100, y=cidades.index, orientation="h",
        labels={"x": "Receita (R$)", "y": "Cidade"},
        color_discrete_sequence=["#0F766E"],
    )
    for figura in (linha, distribuicao, barras):
        figura.update_layout(height=330, margin=dict(t=14, b=18, l=12, r=12), separators=",.")
    return linha, distribuicao, barras
