-- Session-local input of the disposable publisher, after the ordinary proposals.
IF @@TRANCOUNT=0 OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run_id
    AND modelo_id=@model AND modelo_versao=9 AND status='EXECUTANDO' AND tipo_run='INCREMENTAL'
    AND correlation_id=@delivery AND registros_elegiveis=@elegiveis AND avaliados=@elegiveis)
    THROW 51960,'Native run binding refused.',1;
SELECT @run_id run_id,@seal study_input_hash,@attempt attempt,@model model_id,@pin snapshot_hash,
       @lower lower_threshold,@upper upper_threshold,
       N'RUNNER_MASTER_DEV' [authorization] INTO #runner_scope;
DECLARE @fingerprint binary(32);
EXEC auditoria.sp_calcular_fingerprint_modelo_linkage @modelo_id=@model,@fingerprint=@fingerprint OUTPUT;
SELECT @model modelo_id,9 modelo_versao,@fingerprint modelo_fingerprint,o.payload_fitted snapshot_bytes,
       @pin snapshot_sha256,CONVERT(binary(32),o.fit_fingerprint_sha256,2) fit_fingerprint,
       s.lower_threshold limiar_inferior,s.upper_threshold limiar_superior,
       N'RUNNER_MASTER_DEV' politica_versao,1 habilitada INTO #runner_policy
FROM identidade.modelo_linkage_v9_operacional o CROSS JOIN #runner_scope s WHERE o.modelo_id=@model;
SELECT linkage_run_id,pessoa_origem_id,pessoa_observacao_id INTO #runner_members
FROM identidade.linkage_run_vigencia_versao WHERE linkage_run_id=@run_id;

SELECT @run_id run_id,@seal input_hash,r.pessoa_observacao_id observation_id,r.melhor_candidato_uuid candidate,
       r.score_melhor score,r.motivo original_reason,r.status original_status,@pin snapshot_hash,
       CONVERT(binary(32),w.frame,2) frame_hash,1 complete_frame,1 eligible_pass,w.candidates
INTO #runner_evidence FROM identidade.linkage_resultado r JOIN OPENJSON(@witness) WITH (
       id bigint, candidate uniqueidentifier, score decimal(38,28),frame char(64), candidates int) w
 ON r.linkage_run_id=@run_id AND r.pessoa_observacao_id=w.id AND r.melhor_candidato_uuid=w.candidate
WHERE r.status='NAO_RESOLVIDO' AND r.motivo='ABAIXO_T_LINKAGE' AND r.pessoa_uuid_resolvido IS NULL
 AND w.score>=0 AND w.score<@lower AND r.score_melhor<@lower AND CONVERT(decimal(9,8),w.score)=r.score_melhor;
SELECT r.linkage_resultado_id,p.initial_uuid,N'LIMIAR_INFERIOR_V9_GOVERNADO' AS motivo
INTO #runner_proposal
FROM identidade.linkage_resultado r JOIN #runner_members m ON m.pessoa_observacao_id=r.pessoa_observacao_id
JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=m.pessoa_origem_id
JOIN identidade.fn_vigencia_publicacao_linkage(@run_id) v ON v.pessoa_origem_id=m.pessoa_origem_id
WHERE r.linkage_run_id=@run_id AND r.resultado_publicacao='INDEFINIDA' AND v.estado='VIGENTE_NO_RUN'
AND p.estado<>'REFERENCIA' AND p.ultimo_destino_externo_uuid IS NULL
AND NOT EXISTS(SELECT 1 FROM #runner_members x LEFT JOIN #runner_evidence w ON w.observation_id=x.pessoa_observacao_id
               WHERE x.pessoa_origem_id=m.pessoa_origem_id AND w.observation_id IS NULL)
AND NOT EXISTS(SELECT 1 FROM silver.pessoa_observacao o JOIN identidade.vinculo_fonte f ON f.pessoa_observacao_id=o.pessoa_observacao_id
               WHERE o.pessoa_origem_id=m.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
               ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO'));

CREATE UNIQUE CLUSTERED INDEX ix_lower38_proposal ON #runner_proposal(linkage_resultado_id);
-- Only publication-envelope fields are writable. The scorer reason remains immutable.
UPDATE r SET resultado_publicacao='NOVA_IDENTIDADE',pessoa_uuid_publicado=p.initial_uuid,
    status_publicacao='RESOLVIDO',motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO',
    politica_publicacao_versao='RUNNER_MASTER_DEV',
    universo_referencia=CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),@pin,2))
FROM identidade.linkage_resultado r JOIN #runner_proposal p ON p.linkage_resultado_id=r.linkage_resultado_id;
