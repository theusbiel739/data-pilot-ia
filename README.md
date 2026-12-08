# Data Pilot AI

Dashboard de vendas e assistente de IA em português para o desafio **Data Pilot — Análise Inteligente de Dados com Agentes de IA**, do bootcamp Santander — Dados com Python e IA da DIO.

O painel acompanha o faturamento mensal, a participação das categorias e as cinco cidades com maior faturamento. O assistente interpreta perguntas via OpenRouter e seleciona ferramentas de análise. O backend Python valida o recorte, calcula os indicadores e escreve a resposta com os resultados calculados.

![Dashboard executado no Chrome, com os indicadores e os três gráficos](imagens/dashboard.png)

## Dados e critérios de cálculo

A origem oficial do `sales.csv` do desafio não foi confirmada nos materiais acessíveis. O projeto inclui uma [base sintética](data/sales.csv) com **904 pedidos fictícios** de 2025, distribuídos por quatro categorias e sete cidades. Os clientes são identificadores de demonstração.

O [tratamento](data_pilot/dados.py) valida o cabeçalho, lê datas ISO ou brasileiras, normaliza os status e remove duplicatas exatas após a limpeza. Linhas com identificador, data, quantidade, preço ou status inválidos são descartadas. Dimensões ausentes recebem `Não informado`. Um pedido pode ter vários itens, com data, cliente e status consistentes no pedido. No CSV tratado, o separador é `;` e o decimal é `,`. A releitura recalcula a receita de cada linha, preservando os valores em centavos.

| Indicador | Definição |
| --- | --- |
| Receita total | Soma de quantidade × preço unitário somente em pedidos concluídos |
| Pedidos concluídos | IDs distintos de pedidos concluídos |
| Ticket médio | Receita total ÷ pedidos concluídos |
| Clientes únicos | Clientes identificados com pelo menos um pedido concluído |
| Taxa de cancelamento | Pedidos cancelados ÷ (pedidos concluídos + pedidos cancelados). Pendentes estão fora da base elegível |
| Receita média por cliente | Receita dos pedidos concluídos com cliente identificado ÷ clientes únicos |

O painel calcula todos os indicadores no mesmo recorte. As datas são inclusivas. Um pedido com itens de várias categorias é contado uma vez se algum item estiver no recorte, e o faturamento soma apenas os itens selecionados. Quando o denominador é zero, o indicador aparece como indisponível.

## Executar no Mac

Requer Python 3.12. A entrega foi validada no macOS Apple Silicon.

```bash
git clone https://github.com/theusbiel739/data-pilot-ia.git
cd data-pilot-ia
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Abra o endereço informado no terminal. O painel funciona sem chave. Use **Baixar CSV tratado do recorte** no painel ou exporte a base completa com o comando abaixo. A exportação completa é salva em `data/sales_tratado.csv` e pode ser relida com o mesmo carregador.

```bash
python -m data_pilot.dados
```

## Configurar o OpenRouter

1. Crie uma [chave do OpenRouter](https://openrouter.ai/keys) para este projeto.
2. Rode `cp .env.example .env` na raiz e preencha `OPENROUTER_API_KEY` no arquivo local. O Git ignora esse arquivo.
3. Reinicie o Streamlit e abra **Assistente de IA**.

`OPENROUTER_MODEL` é opcional. O padrão é `openrouter/free`, que filtra modelos gratuitos pelas capacidades exigidas na requisição, incluindo chamadas de ferramentas. Se o roteador estiver indisponível, uma opção declarada compatível no catálogo é `scaledown/toolcall:free`, que faz uma chamada de ferramenta por pergunta. Disponibilidade e limites dependem do provedor. [Documentação do roteador](https://openrouter.ai/docs/guides/routing/routers/free-router) · [Modelo alternativo](https://openrouter.ai/scaledown/toolcall:free)

![Assistente executado no Chrome, mostrando o estado sem chave configurada](imagens/assistente.png)

O modelo recebe a pergunta, o catálogo de ferramentas, as categorias disponíveis e até seis mensagens anteriores de consultas bem-sucedidas na sessão, com seus resultados agregados. As linhas de vendas ficam no backend. A consulta usa a base completa por padrão. Para cruzar com o painel, indique os mesmos filtros na pergunta. Para uma consulta mensal sem ano explícito ou inferível da conversa, a instrução ao modelo usa o ano mais recente da base.

### Ferramentas do assistente

| Ferramenta | Exemplo de pergunta |
| --- | --- |
| `receita_total` | Qual foi o faturamento em novembro de 2025? |
| `pedidos_concluidos` | Quantos pedidos foram concluídos? |
| `ticket_medio` | Qual foi o ticket médio em Eletrônicos? |
| `clientes_unicos` | Quantos clientes únicos compraram em novembro? |
| `taxa_cancelamento` | Qual foi a taxa de cancelamento? |
| `receita_media_cliente` | Qual foi a receita média por cliente? |
| `melhor_categoria` | Qual categoria teve maior faturamento? |
| `top_cidades` | Quais são as cinco cidades com maior faturamento? |

Cada ferramenta aceita `inicio` e `fim` em `AAAA-MM-DD` e uma lista de `categorias`, todos opcionais. Perguntas com várias métricas dependem da capacidade do modelo escolhido de retornar várias chamadas. O backend rejeita argumentos e ferramentas desconhecidos, executa cada consulta idêntica uma vez e formata a resposta a partir do cálculo local.

## Arquitetura e tecnologias

| Arquivo | Responsabilidade |
| --- | --- |
| [app.py](app.py) | Dashboard, filtros, exportação e chat com histórico de sessão em Streamlit |
| [data_pilot/dados.py](data_pilot/dados.py) | Carregamento e tratamento com Pandas e NumPy, mais exportação enriquecida |
| [data_pilot/metricas.py](data_pilot/metricas.py) | Filtros, indicadores em centavos e formatação em português |
| [data_pilot/graficos.py](data_pilot/graficos.py) | Gráficos interativos Plotly |
| [data_pilot/ferramentas.py](data_pilot/ferramentas.py) | Catálogo permitido, validação dos argumentos e apresentação das métricas |
| [data_pilot/agente.py](data_pilot/agente.py) | Chat Completions do OpenRouter via Requests |
| [.env.example](.env.example) | Configuração carregada com python-dotenv |
| [tests/](tests/) | Testes Pytest dos dados, das métricas, do agente e da interface |

Além do desafio, inclui receita média por cliente, ranking por cidades, consultas por período, filtros combináveis, exportação do recorte e tratamento de respostas inválidas, limites de uso e falhas de conexão da API.

## Validação e limitações

```bash
python -m pytest -q
```

**55 testes aprovados.** A suíte cobre limpeza, releitura do CSV, métricas e filtros, formatação, consistência dos gráficos, seleção de ferramentas, erros da API e histórico do chat. As respostas de function calling do OpenRouter usadas nos testes são simuladas. O catálogo público do OpenRouter listou suporte a `tools` para os dois modelos documentados. A validação de uma chamada real aguarda uma credencial exclusiva do projeto.

O Streamlit iniciou localmente. No Chrome, foram verificados os três gráficos, a mudança dos indicadores ao filtrar uma categoria, o download do CSV desse recorte e o estado do chat sem chave. Sem filtros, a base registrou **R$ 171.010,80** de receita, **785** pedidos concluídos, ticket médio de **R$ 217,85**, **155** clientes únicos, **9,87%** de cancelamento e **R$ 1.103,30** de receita média por cliente. Os valores são de demonstração.
