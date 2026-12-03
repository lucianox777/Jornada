-- Existing reference procedure in this disposable test DB is the unmodified historical batch.
SET NOCOUNT ON;
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @first uniqueidentifier, @second uniqueidentifier, @model uniqueidentifier, @ambiguous bigint, @corrected bigint,
        @protected bigint, @governed bigint, @conflicted bigint, @retro bigint, @modelVersion int;
SELECT @first=MIN(CASE WHEN po.codigo_pessoa_origem='SEH001' THEN CONVERT(char(36),vf.pessoa_uuid) END),
       @second=MIN(CASE WHEN po.codigo_pessoa_origem='SEH002' THEN CONVERT(char(36),vf.pessoa_uuid) END)
FROM silver.pessoa_observacao po JOIN identidade.vinculo_fonte vf ON vf.pessoa_observacao_id=po.pessoa_observacao_id AND vf.ativo=1;
SELECT @protected=MIN(CASE WHEN codigo_pessoa_origem='SEH001' THEN pessoa_observacao_id END),
       @retro=MIN(CASE WHEN codigo_pessoa_origem='SEH002' THEN pessoa_observacao_id END),
       @governed=MIN(CASE WHEN codigo_pessoa_origem='SEH003' THEN pessoa_observacao_id END),
       @conflicted=MIN(CASE WHEN codigo_pessoa_origem='SEH004' THEN pessoa_observacao_id END),
       @corrected=MIN(CASE WHEN codigo_pessoa_origem='SEH005' THEN pessoa_observacao_id END),
       @ambiguous=MIN(CASE WHEN codigo_pessoa_origem='SEH006' THEN pessoa_observacao_id END)
FROM silver.pessoa_observacao;
SELECT @model=modelo_id,@modelVersion=modelo_versao FROM identidade.linkage_run WHERE linkage_run_id='55555555-5555-4555-8555-555555555555';
IF @model IS NULL OR @first IS NULL OR @second IS NULL OR @corrected IS NULL OR @ambiguous IS NULL THROW 52981,'Fixture Gold incompleta.',1;

UPDATE identidade.vinculo_fonte SET metodo_resolucao='CORRECAO_GOVERNADA',pessoa_uuid=@first WHERE pessoa_observacao_id=@governed AND ativo=1;
UPDATE identidade.vinculo_fonte SET metodo_resolucao='CONFLITO_GOVERNADO',pessoa_uuid=NULL,status='CONFLITO' WHERE pessoa_observacao_id=@conflicted AND ativo=1;
UPDATE identidade.vinculo_fonte SET metodo_resolucao='UUID_JORNADA_RETROALIMENTACAO' WHERE pessoa_observacao_id=@retro AND ativo=1;

-- Tie first on publication, then on start, finally on run ID. The unpublished run
-- is newer than all published runs. An abstention must shadow the older target.
DECLARE @runs TABLE (n int PRIMARY KEY, run_id uniqueidentifier, started datetimeoffset, published datetimeoffset NULL);
INSERT @runs VALUES
 (1,'aaaaaaaa-0000-4000-8000-000000000001','2070-01-01','2070-02-01'),
 (2,'aaaaaaaa-0000-4000-8000-000000000002','2070-01-01','2070-02-02'),
 (3,'aaaaaaaa-0000-4000-8000-000000000003','2070-01-02','2070-02-02'),
 (4,'aaaaaaaa-0000-4000-8000-000000000004','2070-01-02','2070-02-02'),
 (5,'aaaaaaaa-0000-4000-8000-000000000005','2070-01-03',NULL),
 (6,'aaaaaaaa-0000-4000-8000-000000000006','2070-01-01','2070-02-02'),
 (7,'aaaaaaaa-0000-4000-8000-000000000007','2070-02-01T12:00:00','2070-02-01T18:00:00');
INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,iniciado_em,finalizado_em,publicado_em)
SELECT run_id,@model,@modelVersion,'INCREMENTAL',IIF(published IS NULL,'EXECUTANDO','PUBLICADO'),started,published,published FROM @runs;
INSERT identidade.linkage_resultado(linkage_run_id,modelo_id,modelo_versao,pessoa_observacao_id,pessoa_uuid_resolvido,
 melhor_candidato_uuid,score_melhor,status,motivo,calculado_em,resultado_publicacao,pessoa_uuid_publicado,status_publicacao,
 motivo_publicacao,politica_publicacao_versao,publicado_em)
SELECT r.run_id,@model,@modelVersion,v.obs,v.target_uuid,v.target_uuid,0.9,
 IIF(v.target_uuid IS NULL,'CONFLITO','RESOLVIDO'),IIF(v.target_uuid IS NULL,'EMPATE',NULL),r.started,
 IIF(v.target_uuid IS NULL,'INDEFINIDA','ASSOCIACAO_EXISTENTE'),v.target_uuid,IIF(v.target_uuid IS NULL,'CONFLITO','RESOLVIDO'),
 'TESTE','TESTE',COALESCE(r.published,r.started)
FROM @runs r CROSS APPLY (VALUES
 (@corrected,IIF(r.n=4,@second,@first)),(@ambiguous,IIF(r.n=4,CAST(NULL AS uniqueidentifier),@first)),
 (@protected,@second),(@governed,@second),(@conflicted,@first),(@retro,@first)) v(obs,target_uuid);
DECLARE @actual TABLE (p uniqueidentifier, obs bigint, PRIMARY KEY (p,obs));
INSERT @actual SELECT p.uuid,x.pessoa_observacao_id FROM (VALUES(@first),(@second)) p(uuid)
 CROSS APPLY identidade.fn_observacoes_resolvidas_por_uuid(p.uuid) x;
DECLARE @expected TABLE (p uniqueidentifier,obs bigint,PRIMARY KEY(p,obs));
INSERT @expected SELECT DISTINCT pessoa_uuid,pessoa_observacao_id FROM identidade.v_vinculo_corrente
 WHERE pessoa_uuid IN(@first,@second) AND status='RESOLVIDO';
IF EXISTS (SELECT * FROM @expected EXCEPT SELECT * FROM @actual) OR EXISTS (SELECT * FROM @actual EXCEPT SELECT * FROM @expected)
 THROW 52981,'Regra corrente divergiu da view.',1;
IF NOT EXISTS (SELECT 1 FROM @actual WHERE p=@second AND obs=@corrected)
 OR EXISTS (SELECT 1 FROM @actual WHERE p=@first AND obs=@corrected OR obs IN(@conflicted,@ambiguous))
 OR NOT EXISTS (SELECT 1 FROM @actual WHERE p=@first AND obs=@protected)
 OR NOT EXISTS (SELECT 1 FROM @actual WHERE p=@first AND obs=@governed)
 OR NOT EXISTS (SELECT 1 FROM @actual WHERE p=@second AND obs=@retro)
 THROW 52981,'Historico substituido, conflito ou precedencia incorretos.',1;

-- Compare all persisted columns, except the technical time of the recomposition.
DECLARE @cols nvarchar(max)=(SELECT STRING_AGG(CONVERT(nvarchar(max),QUOTENAME(name)),',') WITHIN GROUP(ORDER BY column_id)
 FROM sys.columns WHERE object_id=OBJECT_ID(N'gold.pessoa') AND name<>N'atualizado_em');
DECLARE @capture nvarchar(max)=N'SELECT @json=(SELECT '+@cols+N' FROM gold.pessoa ORDER BY pessoa_uuid FOR JSON PATH, INCLUDE_NULL_VALUES)';
-- Compare the complete relation, including nulls and duplicate rows, on precisely the same history.
SELECT TOP (0) vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em INTO #old_current FROM identidade.v_vinculo_corrente;
INSERT #old_current EXEC #CurrentLinkBeforePerformance;
SELECT vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em,COUNT_BIG(*) AS copies INTO #old_groups FROM #old_current GROUP BY vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em;
SELECT vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em,COUNT_BIG(*) AS copies INTO #new_groups FROM identidade.v_vinculo_corrente GROUP BY vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em;
IF EXISTS (SELECT * FROM #old_groups EXCEPT SELECT * FROM #new_groups)
    OR EXISTS (SELECT * FROM #new_groups EXCEPT SELECT * FROM #old_groups)
    THROW 52981,'Relacao de vinculos correntes diverge da view original.',1;

DECLARE @before nvarchar(max),@reference nvarchar(max),@candidate nvarchar(max);
EXEC sp_executesql @capture,N'@json nvarchar(max) OUTPUT',@before OUTPUT;
SAVE TRANSACTION original;
EXEC #GoldUuidHistoricalOracle @first;
EXEC #GoldUuidHistoricalOracle @second;
EXEC sp_executesql @capture,N'@json nvarchar(max) OUTPUT',@reference OUTPUT;
ROLLBACK TRANSACTION original;
SAVE TRANSACTION after_reference;
DECLARE @attempt int=1;
WHILE @attempt<=2
BEGIN
 EXEC identidade.sp_recompor_gold_pessoa @first;
 EXEC identidade.sp_recompor_gold_pessoa @second;
 EXEC sp_executesql @capture,N'@json nvarchar(max) OUTPUT',@candidate OUTPUT;
 IF @candidate COLLATE Latin1_General_100_BIN2<>@reference COLLATE Latin1_General_100_BIN2
  THROW 52981,'Gold difere do procedimento historico em execucao ou replay.',1;
 SET @attempt+=1;
END;
ROLLBACK TRANSACTION after_reference;
EXEC sp_executesql @capture,N'@json nvarchar(max) OUTPUT',@candidate OUTPUT;
IF @candidate COLLATE Latin1_General_100_BIN2<>@before COLLATE Latin1_General_100_BIN2 THROW 52981,'Rollback Gold incompleto.',1;
ROLLBACK;
