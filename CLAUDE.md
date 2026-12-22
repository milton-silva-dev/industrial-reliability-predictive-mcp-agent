# CLAUDE.md — Industrial Reliability & Predictive Maintenance MCP Agent

## Missão do Projeto
Sistema AI-native para monitoramento preditivo de ativos industriais (OEE, MTBF, MTTR, vibração e temperatura IoT) e geração automatizada de Ordens de Manutenção (OMs) com aprovação humana (Human-in-the-Loop), expondo ferramentas padronizadas via MCP (Model Context Protocol).

## Arquitetura & Princípios de Engenharia
1. **Deterministic-First + Agentic Synthesis:** Cálculos de OEE, MTBF, MTTR, degradação térmica/vibracional e risco de parada não planejada devem ser 100% determinísticos em Python/SQL antes do diagnóstico semântico.
2. **Governança Operacional (ISO 55000 / NIST AI RMF):** Abertura de ordem de parada emergencial de linha crítica exige trilha auditável e flag de revisão do engenheiro de confiabilidade (`human_signoff_required = True`).
3. **MCP Server:** Expor ferramentas limpas e bem tipadas (`analyze_asset_telemetry`, `predict_failure_risk`, `generate_maintenance_work_order`) em `mcp_reliability_server.py`.

## Estrutura de Arquivos Esperada
- `reliability_predictive_engine.py`: Motor determinístico de telemetria industrial (8 ativos críticos: linha de envase, extrusora, caldeira a vapor, compressor centrífugo, chiller industrial, paletizador robótico, bomba centrífuga, reator de mistura), salvando `data/industrial_reliability.db`, `data/reliability_report.json` e gerando um dashboard HTML escuro chamado `painel_confiabilidade_industrial.html`.
- `mcp_reliability_server.py`: Servidor MCP em Python puro via stdio JSON-RPC (sem bibliotecas externas pesadas).
- `tests/test_reliability_engine.py`: Suíte de testes automatizados com `pytest`.
- `.github/workflows/ci.yml`: Pipeline CI/CD instalando `pytest`, executando o motor e rodando `pytest -v`.
- `README.md`: Documentação técnica completa.
