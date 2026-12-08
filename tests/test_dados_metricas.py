from datetime import date
from decimal import Decimal

import pandas as pd
import pytest

from data_pilot import metricas as m
from data_pilot.dados import carregar, csv_tratado
from data_pilot.graficos import figuras


def test_limpeza(vendas):
    assert len(vendas) == 7
    assert list(vendas["pedido_id"].unique()) == ["01", "02", "03", "04", "05"]
    linha = vendas.iloc[-1]
    assert linha["status"] == "Pendente"
    assert linha["cliente"] == linha["cidade"] == "Não informado"
    assert vendas.iloc[1]["data"] == pd.Timestamp("2025-11-01")


def test_colunas_obrigatorias(tmp_path):
    caminho = tmp_path / "invalido.csv"
    caminho.write_text("pedido_id,data\n1,2025-01-01\n")
    with pytest.raises(ValueError, match="Colunas obrigatórias ausentes"):
        carregar(caminho)


def test_pedido_conflitante(tmp_path):
    caminho = tmp_path / "invalido.csv"
    caminho.write_text(
        "pedido_id,data,cliente,produto,categoria,cidade,quantidade,preco_unitario,status\n"
        "1,2025-01-01,Ana,Mouse,Eletrônicos,Recife,1,5.01,Concluído\n"
        "1,2025-01-01,Ana,Fone,Eletrônicos,Recife,1,5.01,Cancelado\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="conflitantes"):
        carregar(caminho)


def test_exportacao_e_releitura(vendas, tmp_path):
    caminho = tmp_path / "tratado.csv"
    exportacao = csv_tratado(vendas)
    assert "2;15,10;Concluído;30,20" in exportacao
    caminho.write_text(exportacao, encoding="utf-8")
    pd.testing.assert_frame_equal(carregar(caminho), vendas)


@pytest.mark.parametrize(("calcular", "esperado"), [
    (m.receita_total, 7750),
    (m.pedidos_concluidos, 3),
    (m.ticket_medio, Decimal(7750) / 3),
    (m.clientes_unicos, 2),
    (m.taxa_cancelamento, Decimal(25)),
    (m.receita_media_cliente, Decimal(3875)),
])
def test_indicadores(vendas, calcular, esperado):
    assert calcular(vendas) == esperado


def test_media_exclui_receita_sem_cliente_identificado(vendas):
    vendas.loc[vendas["pedido_id"].eq("01"), "cliente"] = "Não informado"
    assert m.receita_total(vendas) == 7750
    assert m.clientes_unicos(vendas) == 1
    assert m.receita_media_cliente(vendas) == 4730


def test_recorte_categoria(vendas):
    recorte = m.filtrar(vendas, m.Filtros(categorias=("Casa",)))
    assert m.receita_total(recorte) == 1730
    assert m.taxa_cancelamento(recorte) == 50


def test_recorte_periodo_inclusivo(vendas):
    recorte = m.filtrar(vendas, m.Filtros(date(2025, 11, 1), date(2025, 11, 30)))
    assert m.receita_total(recorte) == 4730
    assert m.pedidos_concluidos(recorte) == 2


def test_recorte_vazio(vendas):
    recorte = m.filtrar(vendas, m.Filtros(fim=date(2025, 9, 30)))
    assert m.receita_total(recorte) == 0
    assert m.ticket_medio(recorte) is None
    assert m.taxa_cancelamento(recorte) is None
    assert m.receita_media_cliente(recorte) is None


@pytest.mark.parametrize(("formatar", "valor", "esperado"), [
    (m.moeda, 123456, "R$ 1.234,56"),
    (m.moeda, Decimal("100.5"), "R$ 1,01"),
    (m.percentual, Decimal("8.125"), "8,13%"),
    (m.numero, 12345, "12.345"),
])
def test_formatacao(formatar, valor, esperado):
    assert formatar(valor) == esperado


def test_graficos_reconciliam_receita(vendas):
    periodo = pd.Timestamp("2025-10-01"), pd.Timestamp("2025-12-31")
    mensal, categorias, cidades = figuras(vendas, *periodo)
    assert list(mensal.data[0].y) == [30.2, 47.3, 0]
    assert dict(zip(categorias.data[0].labels, categorias.data[0].values)) == {
        "Eletrônicos": 60.2, "Casa": 17.3,
    }
    assert list(cidades.data[0].y) == ["Curitiba", "Recife"]
    assert sum(cidades.data[0].x) == pytest.approx(77.5)
