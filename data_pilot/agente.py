"""Cliente OpenRouter. O modelo interpreta a pergunta e o Python escreve os resultados."""

import json
from typing import Any

import pandas as pd
import requests

from .ferramentas import CATALOGO, definicoes, executar, validar

URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO_PADRAO = "openrouter/free"
SEM_FERRAMENTA = (
    "Não consegui associar a pergunta a uma métrica de vendas. "
    "Tente indicar a métrica e, se quiser, o período ou a categoria."
)


class ErroAgente(RuntimeError):
    """Falha com mensagem segura para a interface."""


def _mensagem_api(api_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    try:
        resposta = requests.post(
            URL, headers={"Authorization": f"Bearer {api_key}"}, json=payload,
            timeout=(5, 35), allow_redirects=False,
        )
    except requests.Timeout:
        raise ErroAgente("O OpenRouter demorou para responder. Tente novamente.") from None
    except requests.RequestException:
        raise ErroAgente("Falha de conexão com o OpenRouter.") from None

    codigo = resposta.status_code
    if codigo == 429:
        raise ErroAgente("Limite de uso do OpenRouter atingido. Tente novamente mais tarde.")
    if codigo in (401, 403):
        raise ErroAgente("O OpenRouter recusou a credencial ou o acesso ao modelo.")
    if codigo == 402:
        raise ErroAgente("O OpenRouter exige saldo ou um limite maior para esta configuração.")
    if codigo in (400, 404, 422):
        raise ErroAgente("Requisição recusada. Confira o modelo e a disponibilidade de chamadas de ferramentas no OpenRouter.")
    if codigo >= 500:
        raise ErroAgente("O OpenRouter ou o provedor do modelo está indisponível.")
    if codigo != 200:
        raise ErroAgente("O OpenRouter retornou um status inesperado.")

    try:
        choice = resposta.json()["choices"][0]
        mensagem = choice["message"]
        if not isinstance(mensagem, dict) or choice.get("finish_reason") in ("error", "length"):
            raise ValueError
        return mensagem
    except (ValueError, IndexError, KeyError, TypeError):
        raise ErroAgente("O OpenRouter devolveu uma resposta inválida ou incompleta.") from None


def responder(
    pergunta: str, dados: pd.DataFrame, api_key: str, modelo: str = MODELO_PADRAO,
    historico: list[dict[str, str]] | None = None,
) -> str:
    if not api_key.strip():
        raise ErroAgente("Configure OPENROUTER_API_KEY no arquivo .env para ativar o assistente.")
    if not pergunta.strip() or len(pergunta) > 1500:
        raise ErroAgente("Digite uma pergunta de até 1.500 caracteres.")
    if dados.empty:
        raise ErroAgente("Não há dados válidos para consultar.")
    categorias = sorted(dados["categoria"].unique().tolist())
    ano = dados["data"].max().year
    regras = (
        "Interprete a pergunta em português como analista de vendas. Se houver intenção "
        "de consulta suportada, selecione as ferramentas necessárias. Quando a pergunta "
        "pedir várias métricas, retorne uma chamada para CADA métrica solicitada na mesma "
        "resposta, com os mesmos filtros quando aplicável. Não encerre após a primeira ferramenta. "
        "Se a pergunta pedir "
        "uma categoria ou cidade que mais vendeu, use faturamento como critério. "
        "Use datas ISO e inclua o primeiro e último dia para consultas por mês. "
        f"Para mês sem ano explícito ou subentendido no histórico, use {ano}. "
        "Sem recorte solicitado, omita os argumentos. Use o histórico para resolver referências "
        "como 'e em novembro?'. Nomes de categorias devem coincidir com o catálogo. "
        "Se o recorte ou a métrica pedida não puder ser representado, dispense a chamada. "
        "Não produza números por conta própria."
    )
    mensagem = _mensagem_api(api_key, {
        "model": modelo,
        "messages": [
            {"role": "system", "content": regras},
            *(historico or [])[-6:],
            {"role": "user", "content": pergunta},
        ],
        "tools": definicoes(categorias),
        "tool_choice": "auto",
        "provider": {"require_parameters": True},
        "max_tokens": 1000,
    })
    chamadas = mensagem.get("tool_calls")
    if chamadas is None or chamadas == []:
        return SEM_FERRAMENTA
    if not isinstance(chamadas, list) or len(chamadas) > len(CATALOGO):
        raise ErroAgente("O modelo retornou uma lista de ferramentas inválida.")
    try:
        consultas = {}
        for chamada in chamadas:
            if chamada["type"] != "function":
                raise ValueError
            funcao = chamada["function"]
            nome = funcao["name"]
            if nome not in CATALOGO:
                raise ValueError
            argumentos = json.loads(funcao["arguments"])
            filtros = validar(argumentos, categorias)
            consultas[nome, filtros] = None
    except (KeyError, TypeError, ValueError):
        raise ErroAgente("O modelo sugeriu uma ferramenta ou filtros inválidos. Reformule a pergunta.") from None
    return "\n\n---\n\n".join(executar(nome, dados, filtros) for nome, filtros in consultas)
