-- Session-local input of the disposable publisher, after the ordinary proposals.
IF @@TRANCOUNT=0 OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run_id
    AND modelo_id=@model AND modelo_versao=9 AND status='EXECUTANDO' AND tipo_run='INCREMENTAL'
    AND correlation_id=@delivery AND registros_elegiveis=@elegiveis AND avaliados=@elegiveis)
    THROW 51960,'Native run binding refused.',1;
SELECT @run_id run_id,@seal study_input_hash,@attempt attempt,@model model_id,@pin snapshot_hash,
       CONVERT(decimal(18,8),0.01) lower_threshold,CONVERT(decimal(18,8),0.95) upper_threshold,
       N'EXPERIMENTAL_DEV_ONLY' [authorization] INTO #lower38_scope;
DECLARE @fingerprint binary(32);
EXEC auditoria.sp_calcular_fingerprint_modelo_linkage @modelo_id=@model,@fingerprint=@fingerprint OUTPUT;
SELECT @model modelo_id,9 modelo_versao,@fingerprint modelo_fingerprint,o.payload_fitted snapshot_bytes,
       @pin snapshot_sha256,CONVERT(binary(32),o.fit_fingerprint_sha256,2) fit_fingerprint,
       s.lower_threshold limiar_inferior,s.upper_threshold limiar_superior,
       N'LOWER38_EXPERIMENTAL_DEV_ONLY' politica_versao,1 habilitada INTO #lower38_policy
FROM identidade.modelo_linkage_v9_operacional o CROSS JOIN #lower38_scope s WHERE o.modelo_id=@model;
SELECT linkage_run_id,pessoa_origem_id,pessoa_observacao_id INTO #lower38_members
FROM identidade.linkage_run_vigencia_versao WHERE linkage_run_id=@run_id;
SELECT * INTO #frames FROM OPENJSON(@witness,'$.rows') WITH (
    observation_id bigint '$.source', frame char(64), candidates int, complete bit, eligible bit, leaders nvarchar(max) AS JSON);
CREATE UNIQUE CLUSTERED INDEX ix_lower38_frame ON #frames(observation_id);
IF (SELECT COUNT_BIG(*) FROM #frames)<>@elegiveis OR EXISTS (
    SELECT pessoa_observacao_id FROM identidade.linkage_resultado WHERE linkage_run_id=@run_id
    EXCEPT SELECT observation_id FROM #frames)
    THROW 51961,'Native witness census mismatch.',1;
SELECT @run_id run_id,@seal input_hash,r.pessoa_observacao_id observation_id,r.melhor_candidato_uuid candidate,
       r.score_melhor score,r.motivo original_reason,r.status original_status,@pin snapshot_hash,
       CONVERT(binary(32),j.frame,2) frame_hash,j.complete complete_frame,j.eligible eligible_pass,j.candidates
INTO #lower38_evidence FROM identidade.linkage_resultado r JOIN #frames j ON j.observation_id=r.pessoa_observacao_id
WHERE r.linkage_run_id=@run_id AND r.status='NAO_RESOLVIDO' AND r.motivo='ABAIXO_T_LINKAGE'
  AND r.pessoa_uuid_resolvido IS NULL AND r.score_melhor>=0 AND r.score_melhor<0.01
  AND j.complete=1 AND j.eligible=1 AND j.candidates>0
  AND EXISTS(SELECT 1 FROM OPENJSON(j.leaders) WITH (person uniqueidentifier,score decimal(38,28)) b
    WHERE b.person=r.melhor_candidato_uuid AND b.score<0.01 AND CONVERT(decimal(9,8),b.score)=r.score_melhor);
UPDATE r SET motivo='LIMIAR_INFERIOR_V9_GOVERNADO',resultado_publicacao='NOVA_IDENTIDADE',
             pessoa_uuid_publicado=p.initial_uuid,status_publicacao='RESOLVIDO',
             motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO',
             politica_publicacao_versao='LOWER38_EXPERIMENTAL_DEV_ONLY',
             universo_referencia=CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),@pin,2))
FROM identidade.linkage_resultado r JOIN #lower38_members m ON m.pessoa_observacao_id=r.pessoa_observacao_id
JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=m.pessoa_origem_id
JOIN identidade.fn_vigencia_publicacao_linkage(@run_id) v ON v.pessoa_origem_id=m.pessoa_origem_id
WHERE r.linkage_run_id=@run_id AND r.resultado_publicacao='INDEFINIDA' AND v.estado='VIGENTE_NO_RUN'
AND p.estado<>'REFERENCIA' AND p.ultimo_destino_externo_uuid IS NULL
AND NOT EXISTS(SELECT 1 FROM #lower38_members x LEFT JOIN #lower38_evidence w ON w.observation_id=x.pessoa_observacao_id
               WHERE x.pessoa_origem_id=m.pessoa_origem_id AND w.observation_id IS NULL)
AND NOT EXISTS(SELECT 1 FROM silver.pessoa_observacao o JOIN identidade.vinculo_fonte f ON f.pessoa_observacao_id=o.pessoa_observacao_id
               WHERE o.pessoa_origem_id=m.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
               ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO'));
