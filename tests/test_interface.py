from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from data_pilot import agente
from data_pilot.dados import carregar
from data_pilot.metricas import Filtros, filtrar, moeda, receita_total

APP = Path(__file__).resolve().parents[1] / "app.py"


def test_dashboard_filtros_e_graficos():
    tela = AppTest.from_file(APP, default_timeout=20).run()
    assert not tela.exception
    assert len(tela.get("plotly_chart")) == 3
    assert len(tela.metric) == 6
    tela.multiselect[0].set_value(["Eletrônicos"])
    tela.date_input[0].set_value((date(2025, 11, 1), date(2025, 11, 30))).run()
    recorte = filtrar(carregar(), Filtros(date(2025, 11, 1), date(2025, 11, 30), ("Eletrônicos",)))
    assert not tela.exception
    assert tela.metric[0].value == moeda(receita_total(recorte))
    assert len(tela.get("plotly_chart")) == 3


def test_chat_sem_chave(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    tela = AppTest.from_file(APP, default_timeout=20).run()
    tela.radio[0].set_value("Assistente de IA").run()
    assert not tela.exception
    assert "Assistente desativado" in tela.warning[0].value


def test_chat_historico_com_openrouter_simulado(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "credencial-simulada")
    chamadas = []

    def simular(pergunta, dados, chave, modelo, historico):
        chamadas.append((pergunta, list(historico)))
        return moeda(receita_total(dados))

    monkeypatch.setattr(agente, "responder", simular)
    tela = AppTest.from_file(APP, default_timeout=20).run()
    tela.radio[0].set_value("Assistente de IA").run()
    tela.chat_input[0].set_value("Qual foi o faturamento?").run()
    tela.chat_input[0].set_value("E em novembro?").run()
    assert not tela.exception
    assert len(tela.chat_message) == 4
    assert chamadas[1][1][0]["content"] == "Qual foi o faturamento?"
    tela.button[0].click().run()
    assert not tela.chat_message
