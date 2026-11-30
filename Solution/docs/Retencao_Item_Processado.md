# Retenção de ingestao.item_processado - v3.39

`ingestao.item_processado` é trilha operacional granular e pode crescer para bilhões de linhas em cargas integrais/retransmissões. A v3.38 introduziu; a v3.39 endurece a habilitação e os testes:

- `ingestao.item_processado_resumo`, agregado por Entrega/hora/classe/resultado;
- `ingestao.sp_consolidar_expurgar_item_processado`;
- `Jornada.Operations.Maintenance.Worker`, **desabilitado por padrão** (`ItemProcessedRetention:Enabled=false`).

**Precedência de 29/11/2026.** O PO veda habilitar a retenção e acionar diretamente a procedure de consolidação/expurgo até A7 implementada, integrada e validada, com preservação comprovada da vigência e do corte histórico, e autorização expressa do PO. [Decisão da Frente 1](Decisao_GOV_V9_Vigencia_Cadastral_51835_20261129.md)

A configuração da janela `DetailRetentionDays` está sujeita a essa decisão. Na distribuição, `Enabled=false` e `DetailRetentionDays=0`; habilitar sem informar explicitamente valor positivo faz o Worker falhar no startup (fail-safe). A consolidação preserva as métricas históricas consumidas por `serving.v_bi_qualidade_envios` e `serving.v_bi_vazao_ingestao`; Silver/Gold não são afetadas. A última confirmação/retransmissão por identidade de origem não deve ser eliminada da trilha granular enquanto for a confirmação mais recente disponível.

Antes de Produção, HML deve medir crescimento por dia, tempo do procedimento, impacto em log/locks e necessidade real de particionamento por `processado_em`.


A v3.39 inclui teste de integração dedicado que comprova que a última linha `RETRANSMITIDO` de cada identidade de origem permanece na trilha granular após consolidação/expurgo.
