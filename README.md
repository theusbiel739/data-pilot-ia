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

`OPENROUTER_MODEL` é opcional. O `.env.example` fixa `liquid/lfm-3-1.7b:free`, modelo gratuito validado com as oito ferramentas e com duas métricas na mesma pergunta. Sem essa variável, o código usa `openrouter/free`, que alterna modelos gratuitos compatíveis com ferramentas. Nos testes reais, um dos modelos escolhidos pelo roteador respondeu somente à primeira métrica de uma pergunta composta; por isso o exemplo usa um modelo fixo. Disponibilidade e limites dependem do provedor. [Modelo validado](https://openrouter.ai/liquid/lfm-3-1.7b:free) · [Documentação do roteador](https://openrouter.ai/docs/guides/routing/routers/free-router)

![Conversa real no Chrome: faturamento de novembro de 2025 de R$ 19.440,60, consultado via OpenRouter](imagens/assistente.png)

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

**55 testes automatizados aprovados.** A suíte cobre limpeza, releitura do CSV, métricas e filtros, formatação, consistência dos gráficos, seleção de ferramentas, erros da API e histórico do chat. Nessa suíte, as respostas HTTP do OpenRouter são simuladas para que os testes não dependam de chave, rede ou cota. A validação real foi executada separadamente, conforme os resultados abaixo.

### Conferência de 08/12/2026

A suíte foi executada novamente: **55 testes aprovados**. Uma conferência independente leu o CSV original com `csv.DictReader` e calculou os resultados com `Decimal`, sem usar o carregador nem as funções de cálculo do aplicativo como referência. Foram aprovadas **520 comparações em 65 recortes**: período completo e cada mês de 2025, combinados com todas as categorias e cada categoria individualmente. As comparações cobriram as seis métricas numéricas e os totais por categoria e cidade.

Para novembro de 2025, sem filtro de categoria, o Python confirmou:

| Indicador | Resultado |
| --- | --- |
| Faturamento | **R$ 19.440,60** |
| Pedidos concluídos | 96 |
| Ticket médio | R$ 202,51 |
| Clientes únicos | 74 |
| Taxa de cancelamento | 12,73% |
| Receita média por cliente | R$ 262,71 |
| Categoria com maior faturamento | Casa e cozinha — R$ 8.635,80 |
| Cidade com maior faturamento | Recife — R$ 5.043,10 |

### Chamadas reais ao OpenRouter

A rodada final com `liquid/lfm-3-1.7b:free` aprovou **10 de 10 consultas reais**, todas com HTTP 200 e custo reportado de **US$ 0**. Foi usado `tool_choice=auto`: o modelo escolheu as ferramentas sem receber um nome de função obrigatório. Foram conferidos o nome de cada ferramenta, seus argumentos e os valores da resposta contra cálculos independentes do CSV com `Decimal`.

| Pergunta / recorte | Ferramenta escolhida | Resultado confirmado |
| --- | --- | --- |
| Faturamento em novembro/2025 | `receita_total` | **R$ 19.440,60** |
| Pedidos concluídos em novembro/2025 | `pedidos_concluidos` | 96 |
| Ticket médio em Eletrônicos, ano completo | `ticket_medio` | R$ 245,03 |
| Clientes únicos em novembro/2025 | `clientes_unicos` | 74 |
| Taxa de cancelamento, ano completo | `taxa_cancelamento` | 9,87% |
| Receita média por cliente, ano completo | `receita_media_cliente` | R$ 1.103,30 |
| Categoria com maior faturamento, ano completo | `melhor_categoria` | Casa e cozinha — R$ 66.360,60 |
| Cinco cidades com maior faturamento, ano completo | `top_cidades` | Recife; Porto Alegre; São Paulo; Brasília; Belo Horizonte |
| Faturamento de Eletrônicos em novembro/2025 | `receita_total` com período e categoria | R$ 6.745,50 |
| Ticket médio e pedidos concluídos em novembro/2025 | `ticket_medio` + `pedidos_concluidos` | R$ 202,51 e 96 |

No ranking de cidades, também foram conferidos os cinco valores: **R$ 28.292,80**, **R$ 27.319,50**, **R$ 25.821,80**, **R$ 25.673,00** e **R$ 22.107,00**, respectivamente. As dez respostas levaram de **1,35 a 8,65 segundos** nessa rodada; isso não garante a mesma latência em outras execuções.

Os seis cards do dashboard foram conferidos no recorte de novembro/2025 e coincidiram com os cálculos apresentados acima. A [captura do chat](imagens/assistente.png) registra uma pergunta enviada pela interface do Streamlit e respondida por uma chamada real ao OpenRouter, sem resposta inserida manualmente.

Foi configurada uma chave exclusiva `data-pilot-ia`, armazenada apenas no `.env` local com permissão `0600`, limite total de **US$ 1**, sem renovação automática e validade até **08/03/2027**. O ambiente validado usa exclusivamente um modelo gratuito. A chave não faz parte do Git; cada pessoa deve configurar sua própria credencial. O limite da chave não substitui a escolha de um modelo gratuito. API, cota, disponibilidade do modelo e validade da chave continuam sendo dependências externas.

### Requisitos da DIO

Conferência com o enunciado **Entendendo o Desafio** disponível na plataforma:

- [x] Dois menus: painel e conversa com os dados.
- [x] Tratamento com Pandas, métricas em funções Python e exportação com separador `;` e decimal `,`.
- [x] Indicadores, filtro por categoria e receita mensal em Streamlit e Plotly.
- [x] Catálogo de ferramentas com nome, descrição e parâmetros; validação e execução no backend.
- [x] Melhorias: receita média por cliente, ranking de cidades e consultas por período.
- [x] README com origem sintética dos dados, instalação, configuração, ferramentas e imagem do painel.
- [x] Repositório público na conta do autor, com nome em minúsculas e sem acento.
- [x] Todas as referências locais do README existem e têm conteúdo; `.env` está ignorado e somente `.env.example` está versionado.
- [x] Seleção das oito ferramentas confirmada com chamadas reais ao OpenRouter; números comparados com os cálculos independentes e os cards do painel no mesmo recorte.
- [x] Captura verdadeira da conversa respondida, incluída neste README.

O Streamlit iniciou localmente. No Chrome, foram verificados os três gráficos, a mudança dos indicadores ao filtrar uma categoria, o download do CSV desse recorte e a conversa respondida pelo OpenRouter. Sem filtros, a base registrou **R$ 171.010,80** de receita, **785** pedidos concluídos, ticket médio de **R$ 217,85**, **155** clientes únicos, **9,87%** de cancelamento e **R$ 1.103,30** de receita média por cliente. Os valores são de demonstração.
