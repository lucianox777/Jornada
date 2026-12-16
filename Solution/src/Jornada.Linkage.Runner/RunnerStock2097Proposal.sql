-- Session-local input of the disposable publisher, after the ordinary proposals.
IF @@TRANCOUNT=0 OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run_id
    AND modelo_id=@model AND modelo_versao=9 AND status='EXECUTANDO' AND tipo_run='INCREMENTAL'
    AND correlation_id=@delivery AND registros_elegiveis=@elegiveis AND avaliados=@elegiveis)
    THROW 51960,'Native run binding refused.',1;
SELECT @run_id run_id,@seal study_input_hash,@attempt attempt,@model model_id,@pin snapshot_hash,
       @lower lower_threshold,@upper upper_threshold,
       N'RUNNER_STOCK2097_DEV' [authorization] INTO #runner_scope;
DECLARE @fingerprint binary(32);
EXEC auditoria.sp_calcular_fingerprint_modelo_linkage @modelo_id=@model,@fingerprint=@fingerprint OUTPUT;
SELECT @model modelo_id,9 modelo_versao,@fingerprint modelo_fingerprint,o.payload_fitted snapshot_bytes,
       @pin snapshot_sha256,CONVERT(binary(32),o.fit_fingerprint_sha256,2) fit_fingerprint,
       s.lower_threshold limiar_inferior,s.upper_threshold limiar_superior,
       N'RUNNER_STOCK2097_DEV' politica_versao,1 habilitada INTO #runner_policy
FROM identidade.modelo_linkage_v9_operacional o CROSS JOIN #runner_scope s WHERE o.modelo_id=@model;
SELECT linkage_run_id,pessoa_origem_id,pessoa_observacao_id INTO #runner_members
FROM identidade.linkage_run_vigencia_versao WHERE linkage_run_id=@run_id;
CREATE UNIQUE CLUSTERED INDEX ix_stock2097_run_member ON #runner_members(pessoa_observacao_id);
CREATE INDEX ix_stock2097_run_origin ON #runner_members(pessoa_origem_id,pessoa_observacao_id);

-- Experimental D1/D2 proposals remain independent of immutable raw reasons.
SELECT * INTO #stock2097_member FROM OPENJSON(@stock_members) WITH (id bigint,[group] uniqueidentifier);
CREATE UNIQUE CLUSTERED INDEX ix_stock2097_member ON #stock2097_member(id);
CREATE INDEX ix_stock2097_partition ON #stock2097_member([group],id);
SELECT w.*,r.linkage_resultado_id,p.pessoa_origem_id,p.initial_uuid AS own_initial_uuid,
       destination.initial_uuid AS destination_uuid
INTO #stock2097_proposal
FROM OPENJSON(@stock_witness) WITH (
 id bigint, leader bigint, kind nvarchar(40), size int, [group] uniqueidentifier,
 candidates int, complete bit, frame char(64), score decimal(38,28)) w
JOIN identidade.linkage_resultado r ON r.linkage_run_id=@run_id AND r.pessoa_observacao_id=w.id
JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=w.id
JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
JOIN silver.pessoa_observacao leader ON leader.pessoa_observacao_id=w.leader
JOIN identidade.pessoa_origem_progressiva destination ON destination.pessoa_origem_id=leader.pessoa_origem_id;
CREATE UNIQUE CLUSTERED INDEX ix_stock2097_proposal ON #stock2097_proposal(id);
CREATE INDEX ix_stock2097_proposal_group ON #stock2097_proposal([group],id);
CREATE INDEX ix_stock2097_proposal_origin ON #stock2097_proposal(pessoa_origem_id,id) INCLUDE(destination_uuid,kind);
IF (SELECT COUNT_BIG(*) FROM #stock2097_proposal)<>(SELECT COUNT_BIG(*) FROM OPENJSON(@stock_witness))
 THROW 53071,'STOCK2097_PROPOSAL_MEMBERSHIP',1;
SELECT * INTO #stock2097_pair FROM OPENJSON(@stock_pairs) WITH (
 source bigint '$.Source',target bigint '$.Target',posterior decimal(38,28) '$.Posterior');
CREATE UNIQUE CLUSTERED INDEX ix_stock2097_pair ON #stock2097_pair(source,target);
SELECT * INTO #stock2097_edge FROM OPENJSON(@stock_edges) WITH (a bigint,b bigint);
CREATE UNIQUE CLUSTERED INDEX ix_stock2097_edge ON #stock2097_edge(a,b);
CREATE INDEX ix_stock2097_edge_reverse ON #stock2097_edge(b,a);
-- Consensus is a condition of eligibility, not an error in an ordinary
-- incomplete origin. Remove the entire proposed group when any of its origins
-- has a current version outside that same destination; repeat to a fixed point
-- so no partial complete-link group is ever published.
DECLARE @stock_removed int=1;
WHILE @stock_removed>0
BEGIN
 DELETE p FROM #stock2097_proposal p WHERE p.[group] IN(
  SELECT q.[group] FROM #stock2097_proposal q
  WHERE NOT EXISTS(SELECT 1 FROM #runner_members current_version WHERE current_version.pessoa_observacao_id=q.id
      AND current_version.pessoa_origem_id=q.pessoa_origem_id)
   OR NOT EXISTS(SELECT 1 FROM identidade.fn_vigencia_publicacao_linkage(@run_id) v
      WHERE v.pessoa_origem_id=q.pessoa_origem_id AND v.estado='VIGENTE_NO_RUN')
   OR EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva source WHERE source.pessoa_origem_id=q.pessoa_origem_id
       AND (source.estado='REFERENCIA' OR source.ultimo_destino_externo_uuid IS NOT NULL))
   OR EXISTS(SELECT 1 FROM silver.pessoa_observacao o JOIN identidade.vinculo_fonte f ON f.pessoa_observacao_id=o.pessoa_observacao_id
       WHERE o.pessoa_origem_id=q.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
       ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO'))
   OR EXISTS(SELECT 1 FROM #runner_members m WHERE m.pessoa_origem_id=q.pessoa_origem_id
   AND NOT EXISTS(SELECT 1 FROM #stock2097_proposal v WHERE v.id=m.pessoa_observacao_id
     AND v.destination_uuid=q.destination_uuid AND v.kind=q.kind)));
 SET @stock_removed=@@ROWCOUNT;
END;
-- The controlled publisher independently checks the run membership, origins,
-- complete consensus, graph witnesses and model's own grouping contract.
EXEC runner_dev.validate_stock2097_proposals @run_id,@report;
SELECT linkage_resultado_id,destination_uuid AS initial_uuid,kind AS motivo INTO #runner_proposal
FROM #stock2097_proposal;
UPDATE r SET resultado_publicacao='NOVA_IDENTIDADE',pessoa_uuid_publicado=p.destination_uuid,
 status_publicacao='RESOLVIDO',motivo_publicacao=CONCAT('NOVA_IDENTIDADE_',p.kind),
 politica_publicacao_versao='RUNNER_STOCK2097_DEV',
 universo_referencia=CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),@pin,2))
FROM identidade.linkage_resultado r JOIN #stock2097_proposal p ON p.linkage_resultado_id=r.linkage_resultado_id;
