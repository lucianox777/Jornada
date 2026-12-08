SET XACT_ABORT ON;
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;
BEGIN TRANSACTION;
DECLARE @run uniqueidentifier='38990000-0000-4000-8000-000000000001', @attempt uniqueidentifier='$(Attempt)',
        @arm varchar(20)='$(Arm)', @scenario varchar(20)='$(Case)', @score decimal(9,8)=$(Score),
        @status nvarchar(30)=N'$(Status)', @reason nvarchar(120)=N'$(Reason)',
        @lower decimal(18,8)=0.1, @upper decimal(18,8)=0.95,
        @source bigint, @obs bigint, @initial uniqueidentifier, @candidate uniqueidentifier, @model uniqueidentifier,
        @version int, @fingerprint binary(32), @fit binary(32)=HASHBYTES('SHA2_256',N'LOWER38_FIXTURE_FIT'),
        @parent binary(32)=HASHBYTES('SHA2_256',N'LOWER38_FIXTURE_PARENT'),
        @input binary(32), @second uniqueidentifier,
        @policy nvarchar(120)=N'LOWER38_EXPERIMENTAL_DEV_ONLY';
SELECT @source=o.pessoa_origem_id,@obs=o.pessoa_observacao_id,@initial=p.initial_uuid
FROM silver.pessoa_observacao o JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
WHERE o.codigo_pessoa_origem='LOWER38-PROBE';
SELECT @candidate=v.pessoa_uuid FROM identidade.vinculo_fonte v JOIN silver.pessoa_observacao o
ON o.pessoa_observacao_id=v.pessoa_observacao_id WHERE o.codigo_pessoa_origem='SMS001' AND v.ativo=1;
IF @status='CONFLITO'
    SELECT @second=v.pessoa_uuid FROM identidade.vinculo_fonte v JOIN silver.pessoa_observacao o
    ON o.pessoa_observacao_id=v.pessoa_observacao_id WHERE o.codigo_pessoa_origem='SMS002' AND v.ativo=1;
IF @status='CONFLITO' AND (@second IS NULL OR @second=@candidate) THROW 51952,'Conflict fixture incomplete',1;
SET @input=HASHBYTES('SHA2_256',CONCAT('LOWER38_FIXTURE|',@scenario,'|',@obs,'|',@source,'|',@initial,'|',
    @candidate,'|',@second,'|',@score,'|',@status,'|',@reason,'|',@lower,'|',@upper));
SELECT @model=modelo_id,@version=versao FROM identidade.modelo_linkage WHERE status='ATIVO';
IF @model IS NULL OR @candidate IS NULL OR @initial IS NULL OR @initial=@candidate THROW 51947,'Fixture missing',1;
-- A synthetic snapshot tests the SQL contract; it cannot qualify a #38 threshold.
UPDATE identidade.modelo_linkage SET algoritmo_versao=N'FELLEGI_SUNTER_DECISION_EVIDENCE_COMPOSITE_NOMINAL_V9' WHERE modelo_id=@model;
EXEC auditoria.sp_calcular_fingerprint_modelo_linkage @modelo_id=@model,@fingerprint=@fingerprint OUTPUT;
DECLARE @bytes varbinary(max)=CONVERT(varbinary(max),CONCAT('{"SchemaVersion":"V9_FITTED_SNAPSHOT_V3",',
    '"CandidateGrouping":{"CandidateGrouping":"GOLD"},"FitFingerprintSha256":"',CONVERT(varchar(64),@fit,2),
    '","GoldParentSnapshotSha256":"',CONVERT(varchar(64),@parent,2),'","Threshold":0.95}'));
DECLARE @snapshot binary(32)=HASHBYTES('SHA2_256',@bytes);
SELECT @run run_id,@input study_input_hash,@attempt attempt,@model model_id,@snapshot snapshot_hash,
    @lower lower_threshold,@upper upper_threshold,'EXPERIMENTAL_DEV_ONLY' [authorization] INTO #lower38_scope;
SELECT @model modelo_id,@version modelo_versao,@fingerprint modelo_fingerprint,@bytes snapshot_bytes,
    @snapshot snapshot_sha256,@fit fit_fingerprint,@lower limiar_inferior,@upper limiar_superior,
    @policy politica_versao,1 habilitada INTO #lower38_policy;
SELECT @run run_id,@input input_hash,@obs observation_id,@candidate candidate,@score score,
    @reason original_reason,@status original_status,@snapshot snapshot_hash,HASHBYTES('SHA2_256',CONVERT(binary(16),@candidate)) frame_hash,
    1 complete_frame,1 eligible_pass,1 candidates INTO #lower38_evidence;

IF @scenario='protected'
    INSERT identidade.vinculo_fonte(pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status,resolvido_em)
    VALUES(@obs,@candidate,'CORRECAO_GOVERNADA','RESOLVIDO',SYSDATETIMEOFFSET());
INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,limite_solicitado,escopo_json,
    batch_size,max_parallelism,pessoa_observacao_id_high_watermark,registros_elegiveis,avaliados,resolvidos,nao_resolvidos,
    conflitos,sem_candidato_no_bloco,solicitado_por,motivo,correlation_id,iniciado_em)
VALUES(@run,@model,@version,N'INCREMENTAL',N'PREPARANDO',1,N'{}',1,1,@obs,1,1,IIF(@status='RESOLVIDO',1,0),
    IIF(@status='NAO_RESOLVIDO',1,0),IIF(@status='CONFLITO',1,0),0,N'LOWER38',N'SYNTHETIC_FIXTURE',@run,SYSDATETIMEOFFSET());
INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id) VALUES(@run,@obs);
EXEC identidade.sp_capturar_vigencia_cadastral_linkage @run;
IF NOT EXISTS(SELECT 1 FROM identidade.fn_vigencia_publicacao_linkage(@run) WHERE estado='VIGENTE_NO_RUN'
  AND representante_observacao_id=@obs) THROW 51942,'Fixture not current',1;
UPDATE identidade.linkage_run SET status='EXECUTANDO' WHERE linkage_run_id=@run;
DECLARE @promote bit=IIF(@reason='ABAIXO_T_LINKAGE' AND @score<@lower AND NOT EXISTS(
    SELECT 1 FROM identidade.vinculo_fonte WHERE pessoa_observacao_id=@obs AND ativo=1
    AND metodo_resolucao IN ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO')),1,0);
INSERT identidade.linkage_resultado(linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,pessoa_uuid_resolvido,
    melhor_candidato_uuid,score_melhor,segundo_candidato_uuid,score_segundo,margem,status,motivo,calculado_em,resultado_publicacao,pessoa_uuid_publicado,
    status_publicacao,motivo_publicacao,pessoa_origem_id_publicado,politica_publicacao_versao,universo_referencia,publicado_em)
VALUES(@run,@model,@version,@obs,IIF(@status='RESOLVIDO',@candidate,NULL),@candidate,@score,@second,IIF(@second IS NULL,NULL,@score),IIF(@second IS NULL,NULL,0),@status,
    IIF(@promote=1,N'LIMIAR_INFERIOR_V9_GOVERNADO',@reason),SYSDATETIMEOFFSET(),
    CASE WHEN @promote=1 THEN 'NOVA_IDENTIDADE' WHEN @status='RESOLVIDO' THEN 'ASSOCIACAO_EXISTENTE' ELSE 'INDEFINIDA' END,
    CASE WHEN @promote=1 THEN @initial WHEN @status='RESOLVIDO' THEN @candidate END,
    IIF(@promote=1,'RESOLVIDO',@status),IIF(@promote=1,'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO',@reason),
    @source,IIF(@promote=1,@policy,'LINKAGE_PROGRESSIVE_PUBLICATION_V1'),CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),@snapshot,2)),SYSDATETIMEOFFSET());

/*NEGATIVE_CONTROL*/
/*PUBLICATION*/
/*PUBLICATION*/
DECLARE @expected nvarchar(30)=CASE WHEN @scenario='below' AND @arm='experimental' THEN 'NOVA_IDENTIDADE'
    WHEN @scenario='above' THEN 'ASSOCIACAO_EXISTENTE' ELSE 'INDEFINIDA' END;
IF (SELECT COUNT_BIG(*) FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@run)<>IIF(@scenario='protected',0,1)
    THROW 51943,'Event cardinality or replay mismatch',1;
IF NOT EXISTS(SELECT 1 FROM identidade.linkage_resultado WHERE linkage_run_id=@run AND melhor_candidato_uuid=@candidate
    AND score_melhor=@score AND resultado_publicacao=@expected AND ( @expected='INDEFINIDA' AND pessoa_uuid_publicado IS NULL
    OR @expected='NOVA_IDENTIDADE' AND pessoa_uuid_publicado=@initial AND motivo='LIMIAR_INFERIOR_V9_GOVERNADO'
    OR @expected='ASSOCIACAO_EXISTENTE' AND pessoa_uuid_publicado=@candidate))
    THROW 51944,'Physical publication mismatch',1;
IF @scenario='protected' AND NOT EXISTS(SELECT 1 FROM identidade.v_vinculo_corrente
    WHERE pessoa_observacao_id=@obs AND pessoa_uuid=@candidate AND status='RESOLVIDO')
    THROW 51945,'Protected source changed',1;
IF @expected='INDEFINIDA' AND @scenario<>'protected' AND NOT EXISTS(
    SELECT 1 FROM identidade.linkage_run_decisao_origem WHERE linkage_run_id=@run AND estado='CANDIDATO_SEM_ASSOCIACAO')
    THROW 51946,'Veto missing',1;
EXEC identidade.sp_registrar_transicoes_linkage_run @linkage_run_id=@run;
UPDATE identidade.linkage_run SET status='PUBLICADO',finalizado_em=SYSDATETIMEOFFSET(),publicado_em=SYSDATETIMEOFFSET()
WHERE linkage_run_id=@run;
EXEC identidade.sp_recompor_gold_pessoa @pessoa_uuid=@initial;
IF @expected='NOVA_IDENTIDADE' AND (
    NOT EXISTS(SELECT 1 FROM identidade.v_vinculo_corrente WHERE pessoa_observacao_id=@obs AND pessoa_uuid=@initial AND status='RESOLVIDO')
    OR NOT EXISTS(SELECT 1 FROM gold.pessoa WHERE pessoa_uuid=@initial AND estado_identidade='REFERENCIA')
    OR NOT EXISTS(SELECT 1 FROM serving.v_pessoa WHERE pessoa_uuid=@initial AND estado_identidade='REFERENCIA'))
    THROW 51949,'Promoted reference absent from Gold or Serving',1;
IF @expected<>'NOVA_IDENTIDADE' AND (
    EXISTS(SELECT 1 FROM gold.pessoa WHERE pessoa_uuid=@initial AND estado_identidade='REFERENCIA')
    OR EXISTS(SELECT 1 FROM serving.v_pessoa WHERE pessoa_uuid=@initial AND estado_identidade='REFERENCIA'))
    THROW 51950,'Spurious Gold or Serving reference',1;
ROLLBACK;
IF EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run)
   OR EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@run)
   THROW 51948,'Rollback incomplete',1;
SELECT CONCAT('LOWER38_OK ',CONVERT(varchar(64),@input,2));
