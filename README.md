# Robô de Investimento Automático - Tesouro Direto (Brasil)

Este projeto implementa um robô automático para estratégia de aportes e rebalanceamento de carteira em títulos do Tesouro Direto, com arquitetura modular e preparada para integração com API de corretora.

> ⚠️ **Importante**: este projeto é educacional e de referência. Antes de operar com dinheiro real, valide toda integração com sua corretora e realize testes em ambiente sandbox.

## Funcionalidades

- Integração com fonte de taxas do Tesouro Direto (endpoint configurável).
- Estratégia configurável por objetivo, alocação por tipo de título, risco e aporte mensal.
- Execução periódica de aportes (uma vez ou agendado por intervalo).
- Verificação de saldo antes de enviar ordens.
- Rebalanceamento automático por desvio de alocação (ex.: ±10%).
- Alertas por e-mail e/ou Telegram.
- Logs detalhados em console e arquivo `robotesouro.log`.
- Credenciais via variáveis de ambiente (`.env`).

## Estrutura do projeto

```text
robotesouro/
  __init__.py
  alerts.py        # Serviço de alertas (email/telegram)
  bot.py           # Orquestra o ciclo completo do robô
  broker.py        # Integração com corretora (modo simulado + modo real)
  config.py        # Carregamento e tipagem de configurações
  data_source.py   # Cliente de dados de títulos do Tesouro
  main.py          # CLI e scheduler
  models.py        # Modelos de domínio
  strategy.py      # Estratégia e rebalanceamento
.env.example
pyproject.toml
README.md
```

## Requisitos

- Python 3.10+
- Dependências:
  - `requests`
  - `python-dotenv`

## Instalação

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Configuração

1. Copie o arquivo de exemplo:

```bash
cp .env.example .env
```

2. Ajuste as variáveis conforme seu perfil:

### Estratégia

- `STRATEGY_OBJECTIVE`: objetivo principal (`liquidez_diaria`, `protecao_inflacao`, `retorno_maximo`...)
- `RISK_TOLERANCE`: `conservador`, `moderado` ou `arrojado`
- `TARGET_DURATION_YEARS`: prazo-alvo da estratégia
- `MONTHLY_CONTRIBUTION`: valor de aporte mensal
- `REBALANCE_TOLERANCE_PCT`: tolerância de desvio para rebalanceamento

### Alocação por tipo de título

- `ALLOC_SELIC`
- `ALLOC_IPCA`
- `ALLOC_PREFIXADO`

> Sugestão: manter soma próxima de `1.0`.

### Fonte de dados

- `TESOURO_RATES_URL`: endpoint com dados de taxas e preços dos títulos.
- `REQUEST_TIMEOUT_SECONDS`: timeout das chamadas HTTP.

### Corretora

- `BROKER_BASE_URL`
- `BROKER_API_KEY`
- `BROKER_API_SECRET`
- `BROKER_ACCOUNT_ID`
- `ALLOW_LIVE_ORDERS`

Se `ALLOW_LIVE_ORDERS=false`, o sistema roda em **modo simulado**.

### Alertas

#### Email

- `EMAIL_ENABLED`
- `EMAIL_FROM`
- `EMAIL_TO`
- `SMTP_HOST`
- `SMTP_PORT`
- `SMTP_USER`
- `SMTP_PASSWORD`

#### Telegram

- `TELEGRAM_ENABLED`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

## Execução

### Rodar um ciclo único

```bash
python -m robotesouro.main --mode once
```

### Rodar em loop periódico (ex.: a cada 30 dias)

```bash
python -m robotesouro.main --mode scheduler --interval-days 30
```

## Como funciona o ciclo

1. Busca títulos e taxas na fonte configurada.
2. Seleciona os melhores títulos por tipo (SELIC/IPCA/PREFIXADO), priorizando taxa anual.
3. Gera ordens de aporte mensal com base na alocação configurada.
4. Verifica saldo disponível na corretora.
5. Executa ordens e emite alertas.
6. Calcula alocação atual da carteira e executa rebalanceamento quando necessário.

## Integração com corretora

O módulo `broker.py` já contém:

- **Modo simulado**: útil para desenvolvimento e testes.
- **Modo real**: exemplos de endpoints REST para saldo, posições e ordens.

Você deve adaptar os endpoints e payloads para o padrão exato da sua corretora.

## Segurança e boas práticas

- Nunca versionar `.env` com credenciais reais.
- Usar senha de app para SMTP, quando aplicável.
- Ativar `ALLOW_LIVE_ORDERS=true` apenas após validação em sandbox.
- Monitorar logs e configurar alertas de erro.

## Exemplos de estratégia

### 1) Perfil conservador com liquidez

- Selic: 70%
- IPCA+: 20%
- Prefixado: 10%
- Aporte mensal: R$ 1.000

### 2) Proteção contra inflação de médio/longo prazo

- Selic: 20%
- IPCA+: 70%
- Prefixado: 10%
- Aporte mensal: R$ 2.000

### 3) Busca de retorno prefixado em janela específica

- Selic: 20%
- IPCA+: 20%
- Prefixado: 60%
- Aporte mensal: R$ 1.500

## Próximos passos recomendados

- Criar suite de testes unitários para estratégia/rebalanceamento.
- Adicionar persistência de histórico de ordens e taxas (SQLite/PostgreSQL).
- Integrar autenticação OAuth2/JWT da corretora real.
- Definir regras de venda (não apenas compra) para rebalanceamento completo.
