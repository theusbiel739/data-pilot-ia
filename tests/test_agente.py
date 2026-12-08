import json
from unittest.mock import Mock

import pytest
import requests

from data_pilot import agente
from data_pilot.ferramentas import CATALOGO, executar, validar


def chamada(nome, argumentos):
    return {"type": "function", "function": {"name": nome, "arguments": json.dumps(argumentos)}}


def simular_http(monkeypatch, status=200, **mensagem):
    resposta = Mock(status_code=status)
    resposta.json.return_value = {"choices": [{"message": mensagem, "finish_reason": "tool_calls"}]}
    post = Mock(return_value=resposta)
    monkeypatch.setattr(agente.requests, "post", post)
    return post


@pytest.mark.parametrize(("ferramenta", "esperado"), [
    ("receita_total", "R$ 47,30"),
    ("pedidos_concluidos", "2"),
    ("ticket_medio", "R$ 23,65"),
    ("clientes_unicos", "1"),
    ("taxa_cancelamento", "33,33%"),
    ("receita_media_cliente", "R$ 47,30"),
    ("melhor_categoria", "1. Eletrônicos — R$ 30,00"),
    ("top_cidades", "1. Curitiba — R$ 30,00\n2. Recife — R$ 17,30"),
])
def test_tools_com_http_simulado(vendas, monkeypatch, ferramenta, esperado):
    argumentos = {"inicio": "2025-11-01", "fim": "2025-11-30"}
    post = simular_http(monkeypatch, tool_calls=[chamada(ferramenta, argumentos)])
    retorno = agente.responder("Consulte novembro.", vendas, "credencial-simulada")
    assert f"\n\n{esperado}\n\n" in retorno
    assert retorno == executar(ferramenta, vendas, validar(argumentos, ["Casa", "Eletrônicos"]))
    payload = post.call_args.kwargs["json"]
    assert {tool["function"]["name"] for tool in payload["tools"]} == set(CATALOGO)
    assert "Curitiba" not in json.dumps(payload)
    assert "pedido_id" not in json.dumps(payload)
    post.assert_called_once()


@pytest.mark.parametrize("args", [
    {"inicio": "01/11/2025"}, {"inicio": "2025-11-31"}, {"inicio": "20251101"},
    {"inicio": "2025-11-30", "fim": "2025-11-01"}, {"fim": "3000-01-01"},
    {"categorias": "Casa"}, {"categorias": ["Inválida"]}, {"categorias": [5]},
    {"comando": "outro"}, [], None,
])
def test_argumentos_invalidos(args):
    with pytest.raises(ValueError):
        validar(args, ["Casa"])


def test_multiplas_chamadas_sem_repeticao(vendas, monkeypatch):
    receita = chamada("receita_total", {"categorias": ["Casa"]})
    post = simular_http(monkeypatch, tool_calls=[receita, receita, chamada("taxa_cancelamento", {})])
    resposta = agente.responder("Consulte duas métricas.", vendas, "credencial-simulada")
    assert resposta.count("R$ 17,30") == 1
    assert "25,00%" in resposta
    post.assert_called_once()


@pytest.mark.parametrize("item", [
    chamada("ferramenta_externa", {}),
    chamada("receita_total", {"inicio": 3}),
    {"type": "function", "function": {"name": "receita_total", "arguments": "{"}},
    {"type": "other"},
])
def test_validacao_de_chamadas(vendas, monkeypatch, item):
    simular_http(monkeypatch, tool_calls=[item])
    with pytest.raises(agente.ErroAgente, match="ferramenta ou filtros inválidos"):
        agente.responder("Calcule.", vendas, "credencial-simulada")


@pytest.mark.parametrize(("status", "motivo"), [
    (429, "Limite"), (401, "credencial"), (402, "saldo"),
    (404, "disponibilidade"), (503, "indisponível"),
])
def test_erros_http(vendas, monkeypatch, status, motivo):
    post = simular_http(monkeypatch, status=status)
    with pytest.raises(agente.ErroAgente, match=motivo):
        agente.responder("Consulte.", vendas, "credencial-simulada")
    post.assert_called_once()


def test_timeout(vendas, monkeypatch):
    monkeypatch.setattr(agente.requests, "post", Mock(side_effect=requests.Timeout("detalhe interno")))
    with pytest.raises(agente.ErroAgente, match="demorou"):
        agente.responder("Consulte.", vendas, "credencial-simulada")


def test_json_invalido(vendas, monkeypatch):
    post = simular_http(monkeypatch)
    post.return_value.json.side_effect = ValueError()
    with pytest.raises(agente.ErroAgente, match="resposta inválida"):
        agente.responder("Consulte.", vendas, "credencial-simulada")


def test_texto_com_metrica_inventada_e_ignorado(vendas, monkeypatch):
    simular_http(monkeypatch, content="R$ 900.000,00")
    assert agente.responder("Consulte.", vendas, "credencial-simulada") == agente.SEM_FERRAMENTA


def test_sem_chave(vendas, monkeypatch):
    post = simular_http(monkeypatch)
    with pytest.raises(agente.ErroAgente, match="Configure OPENROUTER_API_KEY"):
        agente.responder("Consulte.", vendas, "")
    post.assert_not_called()
