# Industrial Reliability & Predictive Maintenance MCP Agent

Sistema AI-native para confiabilidade industrial com calculos deterministicos de OEE, MTBF, MTTR, degradacao termica/vibracional e risco de parada nao planejada.

## Arquitetura

- `reliability_predictive_engine.py`: gera telemetria deterministica, calcula indicadores, persiste dados em SQLite, cria o relatorio JSON e o dashboard HTML.
- `mcp_reliability_server.py`: servidor JSON-RPC 2.0 via `stdin/stdout`, sem dependencias externas.
- `tests/test_reliability_engine.py`: testes `pytest`.
- `.github/workflows/ci.yml`: integracao continua.

## Ativos monitorados

1. Linha de envase
2. Extrusora
3. Caldeira a vapor
4. Compressor centrifugo
5. Chiller industrial
6. Paletizador robotico
7. Bomba centrifuga
8. Reator de mistura

## Calculos

- **OEE** = disponibilidade x desempenho x qualidade.
- **MTBF** = horas operacionais / quantidade de falhas.
- **MTTR** = horas de reparo / quantidade de reparos.
- **Risco** combina vibracao, temperatura e perda de OEE. A classificacao pode ser baixa, moderada, alta ou critica.

Ordens emergenciais para ativos criticos ou com risco critico exigem `human_signoff_required = true` e ficam aguardando aprovacao.

## Executar

```powers
python reliability_predictive_engine.py
```

Arquivos gerados:

- `data/industrial_reliability.db`
- `data/reliability_report.json`
- `painel_confiabilidade_industrial.html`

## Testes

```powers
python -m pip install pytest
pytest -v
```

## Servidor MCP

O servidor usa JSON-RPC 2.0 por linha, compativel com transporte stdio:

```powers
python mcp_reliability_server.py
```

Metodos suportados:

- `tools/list`
- `tools/call`
- `initialize`

Ferramentas:

- `analyze_asset_telemetry`
- `predict_failure_risk`
- `generate_maintenance_work_order`

Exemplo de requisicao:

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"analyze_asset_telemetry","arguments":{"asset_id":"AST-001"}}}
```
