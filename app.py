"""Interface Streamlit do Data Pilot AI."""

import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from data_pilot import agente, metricas as m
from data_pilot.dados import BASE, carregar, csv_tratado
from data_pilot.graficos import figuras

st.set_page_config(page_title="Data Pilot AI", page_icon="📊", layout="wide")
load_dotenv(BASE.parents[1] / ".env")


@st.cache_data
def dados_vendas(arquivo_modificado_em: int) -> pd.DataFrame:
    return carregar()


def dashboard(dados: pd.DataFrame) -> None:
    st.title("Dashboard de Vendas")
    st.caption("Acompanhe o faturamento e o desempenho dos pedidos por período e categoria.")

    inicio_base, fim_base = dados["data"].min().date(), dados["data"].max().date()
    with st.sidebar:
        st.subheader("Filtros")
        periodo = st.date_input(
            "Intervalo de datas", value=(inicio_base, fim_base), min_value=inicio_base,
            max_value=fim_base, format="DD/MM/YYYY",
        )
        categorias = st.multiselect(
            "Categorias", sorted(dados["categoria"].unique()), placeholder="Todas as categorias",
        )
    if len(periodo) != 2:
        st.info("Selecione a data final para aplicar o intervalo.")
        return

    inicio, fim = periodo
    recorte = m.filtrar(dados, m.Filtros(inicio, fim, tuple(categorias)))
    st.subheader("Indicadores")
    valores = (
        ("Receita total", m.moeda(m.receita_total(recorte)), "Receita dos pedidos concluídos."),
        ("Pedidos concluídos", m.numero(m.pedidos_concluidos(recorte)), "Contagem de pedidos distintos."),
        ("Ticket médio", m.moeda(m.ticket_medio(recorte)), "Receita dividida pelos pedidos concluídos."),
        ("Clientes únicos", m.numero(m.clientes_unicos(recorte)), "Clientes identificados com pedidos concluídos."),
        ("Taxa de cancelamento", m.percentual(m.taxa_cancelamento(recorte)), "Cancelados ÷ (concluídos + cancelados)."),
        ("Receita média por cliente", m.moeda(m.receita_media_cliente(recorte)), "Receita dos clientes identificados ÷ clientes únicos."),
    )
    for grupo in (valores[:3], valores[3:]):
        for coluna, (rotulo, valor, ajuda) in zip(st.columns(3), grupo):
            coluna.metric(rotulo, valor, help=ajuda, border=True)

    if m.concluidos(recorte).empty:
        st.info("Sem pedidos concluídos neste recorte.")
    else:
        mensal, distribuicao, cidades = figuras(recorte, pd.Timestamp(inicio), pd.Timestamp(fim))
        principal, lateral = st.columns([3, 2])
        with principal.container(border=True):
            st.subheader("Receita mensal")
            st.plotly_chart(mensal, config={"displayModeBar": False, "locale": "pt-BR"})
        with lateral.container(border=True):
            st.subheader("Receita por categoria")
            st.plotly_chart(distribuicao, config={"displayModeBar": False, "locale": "pt-BR"})
        with st.container(border=True):
            st.subheader("Cidades com maior faturamento")
            if len(cidades.data):
                st.plotly_chart(cidades, config={"displayModeBar": False, "locale": "pt-BR"})
            else:
                st.info("Sem cidades identificadas neste recorte.")

    st.download_button(
        "Baixar CSV tratado do recorte", csv_tratado(recorte),
        "sales_tratado.csv", "text/csv; charset=utf-8",
    )


def chat(dados: pd.DataFrame) -> None:
    st.title("Assistente de IA")
    st.caption("Consulte as métricas da base de vendas. Para aplicar um filtro, indique o período ou a categoria na pergunta.")
    chave = os.getenv("OPENROUTER_API_KEY", "").strip()
    modelo = os.getenv("OPENROUTER_MODEL", "").strip() or agente.MODELO_PADRAO
    mensagens = st.session_state.setdefault("mensagens", [])
    historico_api = st.session_state.setdefault("historico_api", [])
    if mensagens and st.sidebar.button("Limpar conversa"):
        mensagens.clear()
        historico_api.clear()
    if not chave:
        st.warning("Assistente desativado. Configure OPENROUTER_API_KEY no arquivo .env para enviar perguntas.")
    if not mensagens:
        st.markdown(
            "**Experimente perguntar**\n\n"
            "- Qual foi o faturamento em novembro?\n"
            "- Qual foi o ticket médio e quantos pedidos foram concluídos?\n"
            "- Quais são as cinco cidades com maior faturamento?"
        )

    for registro in mensagens:
        with st.chat_message(registro["role"]):
            if registro.get("erro"):
                st.error(registro["content"])
            else:
                st.markdown(registro["content"])

    if pergunta := st.chat_input("Pergunte sobre as vendas", disabled=not chave, max_chars=1500):
        usuario = {"role": "user", "content": pergunta}
        mensagens.append(usuario)
        st.chat_message("user").markdown(pergunta)
        with st.chat_message("assistant"), st.spinner("Consultando as métricas…"):
            try:
                resposta = agente.responder(pergunta, dados, chave, modelo, historico_api)
            except agente.ErroAgente as erro:
                st.error(str(erro))
                mensagens.append({"role": "assistant", "content": str(erro), "erro": True})
            else:
                st.markdown(resposta)
                assistente = {"role": "assistant", "content": resposta}
                mensagens.append(assistente)
                historico_api.extend([usuario, assistente])
                del historico_api[:-6]


def main() -> None:
    with st.sidebar:
        st.title("Data Pilot AI")
        pagina = st.radio("Navegação", ["Dashboard de Vendas", "Assistente de IA"])
        st.divider()
        st.caption("Base sintética de demonstração")
    try:
        dados = dados_vendas(BASE.stat().st_mtime_ns)
    except (OSError, ValueError) as erro:
        st.error(f"Falha ao carregar a base de vendas. {erro}")
        return
    if dados.empty:
        st.warning("A base não contém linhas de vendas válidas.")
        return
    if pagina == "Dashboard de Vendas":
        dashboard(dados)
    else:
        chat(dados)


if __name__ == "__main__":
    main()
