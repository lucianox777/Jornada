-- #2097 D1-D4. New, default-off disposable DEV counterpart. Original DT-10,
-- raw results, the original #38 publisher and its guard 51957 are unchanged.
-- Installation is separate from model binding, operator issuance and consumption.
IF SCHEMA_ID(N'runner_dev') IS NULL EXEC(N'CREATE SCHEMA runner_dev AUTHORIZATION dbo');
IF DATABASE_PRINCIPAL_ID('runner_threshold_operator') IS NULL CREATE ROLE runner_threshold_operator;
IF DATABASE_PRINCIPAL_ID('runner_threshold_consumer') IS NULL CREATE ROLE runner_threshold_consumer;
IF OBJECT_ID(N'runner_dev.stock2097_model',N'U') IS NULL
 CREATE TABLE runner_dev.stock2097_model(
  attempt uniqueidentifier NOT NULL, winner binary(32) NOT NULL, parent binary(32) NOT NULL,
  model_id uniqueidentifier NOT NULL REFERENCES identidade.modelo_linkage(modelo_id),
  registered_by sysname NOT NULL, registered_at datetime2 NOT NULL,
  PRIMARY KEY(attempt,winner), UNIQUE(attempt,model_id),
  CHECK(parent=0x6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee AND winner<>parent));
GO
DENY INSERT,UPDATE,DELETE ON runner_dev.stock2097_model TO public;
GO
CREATE OR ALTER PROCEDURE runner_dev.register_stock2097_model
 @attempt uniqueidentifier,@parent varbinary(max),@derived varbinary(max),@model uniqueidentifier AS
BEGIN
 SET NOCOUNT ON;
 EXEC runner_dev.assert_attempt @attempt;
 IF COALESCE(IS_ROLEMEMBER('db_owner'),0)<>1 AND USER_NAME()<>'dbo'
 THROW 52970,'STOCK2097_ADMIN_INSTALLATION_REQUIRED',1;
 DECLARE @winner binary(32)=HASHBYTES('SHA2_256',@derived);
 DECLARE @p varchar(max)=CONVERT(varchar(max),@parent) COLLATE Latin1_General_100_CI_AS_SC_UTF8,
         @d varchar(max)=CONVERT(varchar(max),@derived) COLLATE Latin1_General_100_CI_AS_SC_UTF8;
 IF HASHBYTES('SHA2_256',@parent)<>0x6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee
 OR @winner IS NULL OR ISJSON(@p)<>1 OR ISJSON(@d)<>1
 OR COALESCE(JSON_VALUE(@p,'$.UnpublishedTermPolicy'),'')<>'1'
 OR COALESCE(JSON_VALUE(@d,'$.UnpublishedTermPolicy'),'')<>'2'
 OR EXISTS(SELECT [key] FROM OPENJSON(@p) GROUP BY [key] HAVING COUNT_BIG(*)<>1)
 OR EXISTS(SELECT [key] FROM OPENJSON(@d) GROUP BY [key] HAVING COUNT_BIG(*)<>1)
 OR EXISTS(SELECT 1 FROM OPENJSON(@p) a FULL JOIN OPENJSON(@d) b
    ON a.[key] COLLATE Latin1_General_100_BIN2=b.[key] COLLATE Latin1_General_100_BIN2
    WHERE COALESCE(a.[key],b.[key])<>'UnpublishedTermPolicy'
      AND (a.[key] IS NULL OR b.[key] IS NULL OR a.type<>b.type
        OR COALESCE(a.value,N'') COLLATE Latin1_General_100_BIN2<>COALESCE(b.value,N'') COLLATE Latin1_General_100_BIN2))
 OR NOT EXISTS(SELECT 1 FROM identidade.modelo_linkage m JOIN identidade.modelo_linkage_v9_operacional o ON o.modelo_id=m.modelo_id
    WHERE m.modelo_id=@model AND m.status='RASCUNHO' AND m.versao=9
     AND m.snapshot_referencia=LOWER(CONVERT(char(64),@winner,2))
     AND HASHBYTES('SHA2_256',o.payload_fitted)=@winner)
 THROW 52970,'STOCK2097_DERIVATION_NOT_POLICY_ONLY',1;
 IF EXISTS(SELECT 1 FROM runner_dev.stock2097_model WHERE attempt=@attempt AND winner=@winner AND model_id=@model) RETURN;
 INSERT runner_dev.stock2097_model VALUES(@attempt,@winner,HASHBYTES('SHA2_256',@parent),@model,ORIGINAL_LOGIN(),SYSUTCDATETIME());
END;
GO
DENY EXECUTE ON runner_dev.register_stock2097_model TO runner_threshold_operator,runner_threshold_consumer;
GO
CREATE OR ALTER PROCEDURE runner_dev.issue_stock2097_grant @attempt uniqueidentifier,@winner binary(32),
 @configuration varbinary(max),@expires_at datetime2,@grant_id uniqueidentifier OUTPUT AS
BEGIN
 SET NOCOUNT ON;
 SET XACT_ABORT ON;
 EXEC runner_dev.assert_attempt @attempt;
 IF DATALENGTH(@configuration)<>32 OR @configuration IS NULL OR @expires_at IS NULL OR @expires_at<=SYSUTCDATETIME()
 OR NOT EXISTS(SELECT 1 FROM runner_dev.stock2097_model WHERE attempt=@attempt AND winner=@winner)
 THROW 52970,'STOCK2097_MODEL_AUTHORIZATION',1;
 BEGIN TRANSACTION;
 IF EXISTS(SELECT 1 FROM runner_dev.threshold_grant WITH(TABLOCKX,HOLDLOCK)
   WHERE attempt=@attempt AND (configuration<>@configuration OR winner<>@winner))
 THROW 52985,'RUNNER_THRESHOLD_ATTEMPT_CONFIG_FROZEN',1;
 SET @grant_id=NEWID();
 INSERT runner_dev.threshold_grant(grant_id,attempt,environment,winner,configuration,issued_by,issued_at,expires_at)
 VALUES(@grant_id,@attempt,DB_NAME(),@winner,@configuration,ORIGINAL_LOGIN(),SYSUTCDATETIME(),@expires_at);
 COMMIT;
END;
GO
GRANT EXECUTE ON runner_dev.issue_stock2097_grant TO runner_threshold_operator;
DENY EXECUTE ON runner_dev.issue_stock2097_grant TO runner_threshold_consumer;
GO
CREATE OR ALTER PROCEDURE runner_dev.validate_stock2097_proposals @run_id uniqueidentifier,@report varbinary(max) AS
BEGIN
 SET NOCOUNT ON;
 IF @@TRANCOUNT=0 THROW 52984,'RUNNER_THRESHOLD_PUBLICATION_TX_REQUIRED',1;
 DECLARE @json varchar(max)=CONVERT(varchar(max),@report),@lower decimal(38,28),@upper decimal(38,28),
  @minimum decimal(38,28),@cap int;
 SELECT @lower=lower_threshold,@upper=upper_threshold FROM #runner_scope WHERE run_id=@run_id;
 SELECT @minimum=TRY_CONVERT(decimal(38,28),JSON_VALUE(CONVERT(varchar(max),o.payload_fitted),'$.CandidateGrouping.MinimumPairPosterior')),
        @cap=TRY_CONVERT(int,JSON_VALUE(CONVERT(varchar(max),o.payload_fitted),'$.CandidateGrouping.MaximumObservationsPerIdentity'))
 FROM #runner_scope s JOIN identidade.modelo_linkage_v9_operacional o ON o.modelo_id=s.model_id;
 IF @lower<>.05 OR @lower IS NULL OR @upper<>.95 OR @upper IS NULL OR @minimum<>.99 OR @minimum IS NULL OR @cap<2 OR @cap IS NULL
 OR COALESCE(JSON_VALUE(@json,'$.schema'),'')<>'V9_STOCK_INDEFINIDA_2097_D1_D4_D8_V2'
 THROW 53072,'STOCK2097_FROZEN_PARAMETERS',1;
 -- The scorer partitions the ENTIRE frozen run, including historical pending
 -- versions. Vigencia is a different subset, used below for creation eligibility
 -- and full origin consensus; it must not redefine the authenticated run census.
 IF EXISTS(SELECT pessoa_observacao_id FROM identidade.linkage_run_item WHERE linkage_run_id=@run_id
      EXCEPT SELECT id FROM #stock2097_member)
 OR EXISTS(SELECT id FROM #stock2097_member EXCEPT SELECT pessoa_observacao_id
      FROM identidade.linkage_run_item WHERE linkage_run_id=@run_id)
 OR EXISTS(SELECT 1 FROM #stock2097_member WHERE id IS NULL OR [group] IS NULL)
 OR EXISTS(SELECT 1 FROM #stock2097_edge e WHERE e.a>=e.b
      OR NOT EXISTS(SELECT 1 FROM #stock2097_member WHERE id=e.a)
      OR NOT EXISTS(SELECT 1 FROM #stock2097_member WHERE id=e.b))
 OR EXISTS(SELECT 1 FROM #stock2097_pair p WHERE p.source=p.target OR p.posterior<0 OR p.posterior>1
      OR NOT EXISTS(SELECT 1 FROM #stock2097_edge e WHERE e.a=CASE WHEN p.source<p.target THEN p.source ELSE p.target END
          AND e.b=CASE WHEN p.source<p.target THEN p.target ELSE p.source END))
 THROW 53073,'STOCK2097_CENSUS_MEMBERSHIP',1;
 IF EXISTS(SELECT 1 FROM #stock2097_proposal p
  JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=p.linkage_resultado_id
  JOIN identidade.pessoa_origem_progressiva source ON source.pessoa_origem_id=p.pessoa_origem_id
  WHERE p.id IS NULL OR p.leader IS NULL OR p.kind IS NULL OR p.kind NOT IN('ESTOQUE_2097_ISOLADO','ESTOQUE_2097_GRUPO_COESO')
   OR p.candidates IS NULL OR p.candidates<0 OR p.frame IS NULL OR TRY_CONVERT(binary(32),p.frame,2) IS NULL
   OR p.[group] IS NULL OR p.size IS NULL OR p.score IS NULL OR p.score<0 OR p.score>=@upper
   OR r.motivo IS NULL OR r.score_melhor IS NULL OR p.id<>r.pessoa_observacao_id OR r.linkage_run_id<>@run_id OR r.status<>'NAO_RESOLVIDO'
   OR r.pessoa_uuid_resolvido IS NOT NULL OR CONVERT(decimal(9,8),p.score)<>r.score_melhor
   OR NOT EXISTS(SELECT 1 FROM #stock2097_member m WHERE m.id=p.id AND m.[group]=p.[group])
   OR r.modelo_id<>(SELECT model_id FROM #runner_scope) OR source.estado='REFERENCIA' OR source.ultimo_destino_externo_uuid IS NOT NULL
   OR NOT EXISTS(SELECT 1 FROM #runner_members m WHERE m.pessoa_observacao_id=p.id AND m.pessoa_origem_id=p.pessoa_origem_id)
   OR (p.candidates>0 AND (p.complete IS NULL OR p.complete<>1 OR r.melhor_candidato_uuid IS NULL
       OR r.motivo<>'ABAIXO_T_LINKAGE'))
   OR (p.candidates=0 AND (r.melhor_candidato_uuid IS NOT NULL OR r.segundo_candidato_uuid IS NOT NULL
       OR p.score<>0 OR r.motivo NOT IN('SEM_CANDIDATO_NO_RULESET_BLOCKING','V9_R1_INDEFINIDO_SEM_INDICIO','V9_R1_INDEFINIDO_CANDIDATO_FRACO')))
   OR EXISTS(SELECT 1 FROM silver.pessoa_observacao o JOIN identidade.vinculo_fonte f ON f.pessoa_observacao_id=o.pessoa_observacao_id
       WHERE o.pessoa_origem_id=p.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
       ('CPF_DETERMINISTICO','UUID_JORNADA_RETROALIMENTACAO','CORRECAO_GOVERNADA','CONFLITO_GOVERNADO'))
   OR EXISTS(SELECT 1 FROM #runner_members m WHERE m.pessoa_origem_id=p.pessoa_origem_id AND NOT EXISTS(
       SELECT 1 FROM #stock2097_proposal q WHERE q.id=m.pessoa_observacao_id AND q.kind=p.kind AND q.destination_uuid=p.destination_uuid))
   OR NOT EXISTS(SELECT 1 FROM identidade.fn_vigencia_publicacao_linkage(@run_id) v
       WHERE v.pessoa_origem_id=p.pessoa_origem_id AND v.estado='VIGENTE_NO_RUN'))
 THROW 52972,'STOCK2097_CREATION_GUARDS',1;
 IF EXISTS(SELECT 1 FROM #stock2097_proposal p WHERE
  (p.kind='ESTOQUE_2097_ISOLADO' AND (p.size<>1 OR (SELECT COUNT_BIG(*) FROM #stock2097_member m WHERE m.[group]=p.[group])<>1 OR p.leader<>p.id OR p.candidates=0 OR p.score>=@lower
    OR EXISTS(SELECT 1 FROM #stock2097_edge e LEFT JOIN #stock2097_pair pair
        ON pair.source=p.id AND pair.target=CASE WHEN e.a=p.id THEN e.b ELSE e.a END
        WHERE (e.a=p.id OR e.b=p.id) AND (pair.posterior IS NULL OR pair.posterior>=@lower))))
  OR (p.kind='ESTOQUE_2097_GRUPO_COESO' AND (p.size<2 OR p.size>@cap
    OR p.size<>(SELECT COUNT_BIG(*) FROM #stock2097_proposal q WHERE q.[group]=p.[group])
    OR p.size<>(SELECT COUNT_BIG(*) FROM #stock2097_member q WHERE q.[group]=p.[group])
    OR p.leader<>(SELECT MIN(q.id) FROM #stock2097_proposal q WHERE q.[group]=p.[group])
    OR EXISTS(SELECT 1 FROM #stock2097_proposal q LEFT JOIN #stock2097_pair pair ON pair.source=p.id AND pair.target=q.id
        WHERE q.[group]=p.[group] AND q.id<>p.id AND (pair.posterior IS NULL OR pair.posterior<@minimum
          OR q.leader<>p.leader OR q.destination_uuid<>p.destination_uuid OR q.kind<>p.kind)))))
 THROW 52973,'STOCK2097_GRAPH_OR_COHESION',1;
END;
GO
GRANT EXECUTE ON runner_dev.validate_stock2097_proposals TO runner_threshold_consumer;

GO
CREATE OR ALTER PROCEDURE runner_dev.publish_stock2097 @linkage_run_id uniqueidentifier,
 @grant_id uniqueidentifier,@attempt uniqueidentifier,@report varbinary(max),@observacao_escalar bigint=NULL AS
BEGIN
 SET XACT_ABORT ON;
 DECLARE @run_id uniqueidentifier=@linkage_run_id,@configuration binary(32)=HASHBYTES('SHA2_256',@report),
 @winner binary(32)=TRY_CONVERT(binary(32),JSON_VALUE(CONVERT(varchar(max),@report),'$.winnerSha256'),2);
 EXEC runner_dev.assert_attempt @attempt;
 IF COALESCE(IS_ROLEMEMBER('runner_threshold_consumer'),0)<>1 OR USER_NAME()='dbo'
 OR COALESCE(IS_ROLEMEMBER('db_owner'),1)<>0 OR COALESCE(IS_SRVROLEMEMBER('sysadmin'),1)<>0
 THROW 52983,'RUNNER_THRESHOLD_SEPARATE_PRINCIPAL_REQUIRED',1;
 DECLARE @json varchar(max)=CONVERT(varchar(max),@report);
 IF NOT EXISTS(SELECT 1 FROM #runner_scope WHERE attempt=@attempt AND run_id=@run_id AND snapshot_hash=@winner
 AND study_input_hash=@configuration AND lower_threshold=TRY_CONVERT(decimal(38,28),JSON_VALUE(@json,'$.parameters.lower'))
 AND upper_threshold=TRY_CONVERT(decimal(38,28),JSON_VALUE(@json,'$.parameters.upper')))
 THROW 52982,'RUNNER_THRESHOLD_GRANT_UNAVAILABLE',1;
 IF COALESCE(JSON_VALUE(@json,'$.schema'),'')<>'V9_STOCK_INDEFINIDA_2097_D1_D4_D8_V2'
 OR NOT EXISTS(SELECT 1 FROM runner_dev.stock2097_model WHERE winner=@winner AND attempt=@attempt)
 THROW 52970,'STOCK2097_MODEL_AUTHORIZATION',1;
 EXEC runner_dev.validate_stock2097_proposals @run_id,@report;
 SELECT TOP(0) @run_id run_id,@configuration input_hash,CAST(0 AS bigint) observation_id,
 CAST(NULL AS uniqueidentifier) candidate,CAST(0 AS decimal(38,28)) score,CAST(NULL AS nvarchar(120)) original_reason,
 CAST(NULL AS nvarchar(30)) original_status,@winner snapshot_hash,CAST(NULL AS binary(32)) frame_hash,
 CAST(0 AS int) complete_frame,CAST(0 AS int) eligible_pass,CAST(0 AS int) candidates INTO #runner_evidence;
 EXEC runner_dev.consume_threshold_grant @grant_id,@attempt,@winner,@configuration,@run_id;
    IF @@TRANCOUNT=0 OR (SELECT COUNT_BIG(*) FROM #runner_scope)<>1
       OR NOT EXISTS(
          SELECT 1 FROM #runner_scope s
          WHERE s.run_id=@linkage_run_id AND s.attempt IS NOT NULL
            AND s.lower_threshold>=0 AND s.lower_threshold<s.upper_threshold AND s.upper_threshold<=1
            AND s.snapshot_hash IS NOT NULL AND s.study_input_hash IS NOT NULL
            AND s.[authorization]='RUNNER_STOCK2097_DEV'
            AND DB_NAME() COLLATE Latin1_General_100_BIN2=
                CONCAT('JornadaV9Dev_',REPLACE(LOWER(CONVERT(varchar(36),s.attempt)),'-',''))
            AND EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.V9.DevAttempt'
                       AND TRY_CONVERT(uniqueidentifier,CONVERT(nvarchar(36),value))=s.attempt)
            AND EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile'
                       AND CONVERT(nvarchar(80),value) COLLATE Latin1_General_100_BIN2=N'Development'))
       THROW 51940,'Lower38 disposable attempt or experimental authorization mismatch.',1;

    IF EXISTS (
       SELECT pessoa_origem_id,pessoa_observacao_id FROM identidade.linkage_run_vigencia_versao
       WHERE linkage_run_id=@linkage_run_id
       EXCEPT SELECT pessoa_origem_id,pessoa_observacao_id FROM #runner_members WHERE linkage_run_id=@linkage_run_id)
       OR EXISTS (SELECT pessoa_origem_id,pessoa_observacao_id FROM #runner_members
           EXCEPT SELECT pessoa_origem_id,pessoa_observacao_id FROM identidade.linkage_run_vigencia_versao
           WHERE linkage_run_id=@linkage_run_id)
       OR EXISTS (SELECT 1 FROM #runner_members WHERE linkage_run_id<>@linkage_run_id)
       THROW 51956,'Lower38 version coverage inconsistent with the run.',1;

    IF NOT EXISTS (
        SELECT 1 FROM #runner_scope s
        JOIN identidade.modelo_linkage m WITH(HOLDLOCK) ON m.modelo_id=s.model_id
        JOIN identidade.modelo_linkage_v9_operacional o WITH(HOLDLOCK) ON o.modelo_id=m.modelo_id
        JOIN #runner_policy p ON p.modelo_id=m.modelo_id AND p.modelo_versao=m.versao
        WHERE s.run_id=@linkage_run_id AND s.model_id=(SELECT model_id FROM runner_dev.stock2097_model WHERE attempt=@attempt AND winner=@winner)
          AND s.snapshot_hash=@winner AND p.snapshot_sha256=s.snapshot_hash
          AND m.versao=9 AND m.status=N'RASCUNHO' AND m.deduplicacao_metodo=N'V9_DEV_E2E_DISPOSABLE'
          AND m.snapshot_referencia=LOWER(CONVERT(char(64),@winner,2)) AND o.winner_snapshot_sha256=LOWER(CONVERT(char(64),@winner,2))
          AND o.status=N'TEST_ONLY' AND o.contrato=N'JORNADA_V9_OPERATIONAL_SQL_MODEL_V1'
          AND o.snapshot_schema=N'V9_FITTED_SNAPSHOT_V3' AND o.joint_cell_count=81
          AND o.tf_slot_count=4 AND o.blocking_pass_count>0
          AND HASHBYTES('SHA2_256',o.payload_fitted)=s.snapshot_hash
          AND HASHBYTES('SHA2_256',p.snapshot_bytes)=s.snapshot_hash
          AND TRY_CONVERT(binary(32),o.fit_fingerprint_sha256,2)=p.fit_fingerprint
          AND o.projection_fingerprint_sha256=JSON_VALUE(CONVERT(varchar(max),o.payload_fitted)
              COLLATE Latin1_General_100_CI_AS_SC_UTF8,'$.ProjectionFingerprintSha256'))
        THROW 51957,'Lower38 native winner binding failed.',1;
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @@TRANCOUNT = 0
        THROW 51801, 'DT-10: publicação progressiva em lote exige transação explícita.', 1;

    DECLARE @isolation SMALLINT;
    SELECT @isolation = transaction_isolation_level
    FROM sys.dm_exec_sessions
    WHERE session_id = @@SPID;
    IF @isolation <> 4
        THROW 51825, 'DT-10: publicação em lote exige isolamento SERIALIZABLE.', 1;

    -- O mesmo lock do runner serializa a publicação quando a procedure é chamada
    -- diretamente por integrações e impede a interposição de dois runs.
    DECLARE @publication_lock INT;
    EXEC @publication_lock = sys.sp_getapplock
        @Resource=N'Jornada.Linkage.Runner.Publish',
        @LockMode=N'Exclusive',
        @LockOwner=N'Transaction',
        @LockTimeout=60000;
    IF @publication_lock < 0
        THROW 51826, 'DT-10: não foi possível serializar o run.', 1;

    DECLARE @status NVARCHAR(30), @avaliados BIGINT, @elegiveis BIGINT,
            @itens BIGINT, @resultados BIGINT;
    SELECT @status=status, @avaliados=avaliados, @elegiveis=registros_elegiveis
    FROM identidade.linkage_run WITH(UPDLOCK,HOLDLOCK)
    WHERE linkage_run_id=@linkage_run_id;

    IF @status IS NULL OR @status<>N'EXECUTANDO'
        THROW 51803, 'DT-10: somente run EXECUTANDO pode publicar.', 1;

    SELECT @itens=COUNT_BIG(*)
    FROM identidade.linkage_run_item WITH(HOLDLOCK)
    WHERE linkage_run_id=@linkage_run_id;

    SELECT @resultados=COUNT_BIG(*)
    FROM identidade.linkage_resultado WITH(UPDLOCK,HOLDLOCK)
    WHERE linkage_run_id=@linkage_run_id;

    IF @avaliados<>@elegiveis OR @itens<>@elegiveis OR @resultados<>@elegiveis
        THROW 51818, 'DT-10: run incompleto não pode publicar identidade progressiva.', 1;

    IF EXISTS(
        SELECT 1 FROM identidade.linkage_resultado r WITH(HOLDLOCK)
        WHERE r.linkage_run_id=@linkage_run_id
          AND NOT EXISTS(
              SELECT 1 FROM identidade.linkage_run_item i WITH(HOLDLOCK)
              WHERE i.linkage_run_id=r.linkage_run_id
                AND i.pessoa_observacao_id=r.pessoa_observacao_id))
        OR EXISTS(
        SELECT 1 FROM identidade.linkage_run_item i WITH(HOLDLOCK)
        WHERE i.linkage_run_id=@linkage_run_id
          AND NOT EXISTS(
              SELECT 1 FROM identidade.linkage_resultado r WITH(HOLDLOCK)
              WHERE r.linkage_run_id=i.linkage_run_id
                AND r.pessoa_observacao_id=i.pessoa_observacao_id))
        THROW 51820, 'DT-10: universo do run divergente da evidência materializada.', 1;

    DECLARE @origem_escalar bigint;
    IF @observacao_escalar IS NOT NULL
    BEGIN
        SELECT @origem_escalar=p.pessoa_origem_id
        FROM identidade.linkage_run_item i JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=i.pessoa_observacao_id
        WHERE i.linkage_run_id=@linkage_run_id AND i.pessoa_observacao_id=@observacao_escalar;
        IF @origem_escalar IS NULL THROW 51804,'DT-10: observacao escalar sem origem no run.',1;
    END;

    -- Snapshot estável dos resultados e precedência determinística/governada.
    -- MAX(protegido) por origem abaixo impede publicar um irmão probabilístico
    -- quando QUALQUER observação da mesma origem tem precedência.
    SELECT r.linkage_resultado_id, r.pessoa_observacao_id, po.pessoa_origem_id,
           po.versao_interna, r.resultado_publicacao, r.pessoa_uuid_publicado,
           r.status_publicacao, r.motivo_publicacao, r.politica_publicacao_versao,
           r.universo_referencia, r.status AS raw_status, r.motivo AS raw_motivo, proposal.motivo AS proposal_reason,
           r.modelo_id, r.modelo_versao,
           CASE WHEN EXISTS(
               SELECT 1 FROM identidade.vinculo_fonte vf WITH(HOLDLOCK)
               WHERE vf.pessoa_observacao_id=r.pessoa_observacao_id AND vf.ativo=1
                 AND vf.metodo_resolucao IN(
                     N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                     N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'))
               THEN 1 ELSE 0 END AS protegido
    INTO #dt10_rows
    FROM identidade.linkage_resultado r WITH(UPDLOCK,HOLDLOCK)
    LEFT JOIN #runner_proposal proposal ON proposal.linkage_resultado_id=r.linkage_resultado_id
    JOIN silver.pessoa_observacao po WITH(HOLDLOCK)
      ON po.pessoa_observacao_id=r.pessoa_observacao_id
    WHERE r.linkage_run_id=@linkage_run_id AND (@observacao_escalar IS NULL OR po.pessoa_origem_id=@origem_escalar);

    IF EXISTS(
        SELECT 1 FROM #dt10_rows x
        WHERE x.pessoa_origem_id IS NOT NULL
          AND NOT EXISTS(
              SELECT 1 FROM identidade.pessoa_origem_progressiva p WITH(HOLDLOCK)
              WHERE p.pessoa_origem_id=x.pessoa_origem_id))
        THROW 51819, 'DT-10: origem persistente sem initial_uuid.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_rows x
        JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=x.linkage_resultado_id
        WHERE x.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%'
          AND (r.melhor_candidato_uuid IS NOT NULL OR r.segundo_candidato_uuid IS NOT NULL
               OR r.pessoa_uuid_resolvido IS NOT NULL))
        THROW 51835, 'DT-10: ausencia literal contradiz a propria observacao.',1;

    -- Uma decisão direta antiga que já foi aplicada não se recalcula no retry.
    DELETE x FROM #dt10_rows x JOIN identidade.linkage_run_decisao_origem d
      ON d.linkage_run_id=@linkage_run_id AND d.pessoa_origem_id=x.pessoa_origem_id;


    IF EXISTS (SELECT 1 FROM #dt10_rows x WHERE
        (x.proposal_reason IS NOT NULL AND
         ((COALESCE(x.raw_motivo,N'')<>N'ABAIXO_T_LINKAGE' AND NOT(x.proposal_reason=N'ESTOQUE_2097_GRUPO_COESO' AND x.raw_motivo IN(N'V9_R1_INDEFINIDO_SEM_INDICIO',N'V9_R1_INDEFINIDO_CANDIDATO_FRACO',N'SEM_CANDIDATO_NO_RULESET_BLOCKING')))
          OR x.proposal_reason NOT IN(N'ESTOQUE_2097_ISOLADO',N'ESTOQUE_2097_GRUPO_COESO')
          OR COALESCE(x.motivo_publicacao,N'')<>CONCAT(N'NOVA_IDENTIDADE_',x.proposal_reason)))
        OR (x.motivo_publicacao=N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO' AND x.proposal_reason IS NULL))
        THROW 51965,'Disposable proposal or raw reason mismatch.',1;
    -- A7 já fixou a observação vigente antes do score.
    SELECT o.pessoa_origem_id,COALESCE(a.estado,'EVIDENCIA_INCOMPLETA') AS estado,
           a.representante_observacao_id
    INTO #vigencia
    FROM (SELECT DISTINCT pessoa_origem_id FROM #dt10_rows WHERE pessoa_origem_id IS NOT NULL) o
    LEFT JOIN identidade.fn_vigencia_publicacao_linkage(@linkage_run_id) a ON a.pessoa_origem_id=o.pessoa_origem_id
    OPTION (HASH JOIN, RECOMPILE);

    -- Um corte somente histórico não emite evento de decisão para a origem.
    -- Guardar a referência do ledger, quando existente, sem votar sobre o score histórico.
    UPDATE r SET progressiva_versao=p.versao,
        resultado_publicacao=IIF(p.estado='REFERENCIA',N'ASSOCIACAO_EXISTENTE',N'INDEFINIDA'),
        pessoa_uuid_publicado=IIF(p.estado='REFERENCIA',p.canonical_uuid,NULL),
        status_publicacao=IIF(p.estado='REFERENCIA',N'RESOLVIDO',IIF(x.raw_status='CONFLITO',N'CONFLITO',N'NAO_RESOLVIDO')),
        motivo_publicacao=IIF(p.estado='REFERENCIA',N'REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM',N'SEM_PROPOSTA_VIGENTE')
    FROM #dt10_rows x JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva p WITH(UPDLOCK,HOLDLOCK) ON p.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=x.linkage_resultado_id
    WHERE v.estado='SEM_PROPOSTA_VIGENTE' AND x.protegido=0;

    INSERT identidade.linkage_run_decisao_origem(linkage_run_id,pessoa_origem_id,estado,representante_observacao_id,progressiva_versao)
    SELECT @linkage_run_id,v.pessoa_origem_id,v.estado,v.representante_observacao_id,p.versao
    FROM #vigencia v JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=v.pessoa_origem_id
    WHERE v.estado='SEM_PROPOSTA_VIGENTE';

    ;WITH propostas AS (
        SELECT x.*,MAX(x.protegido) OVER(PARTITION BY x.pessoa_origem_id) AS origem_protegida
        FROM #dt10_rows x WHERE x.pessoa_origem_id IS NOT NULL
    )
    SELECT x.pessoa_origem_id, x.pessoa_observacao_id AS leader_observacao_id,
           x.resultado_publicacao, x.pessoa_uuid_publicado, x.status_publicacao,
           x.motivo_publicacao, x.politica_publicacao_versao, x.universo_referencia,
           x.raw_status, x.raw_motivo, x.proposal_reason, x.modelo_id, x.modelo_versao,
           p.initial_uuid, p.canonical_uuid AS current_uuid, p.estado AS current_state,
           p.versao AS current_version, p.ultimo_destino_externo_uuid,
           e.versao AS replay_version,
           CASE WHEN e.versao IS NOT NULL
                 OR (x.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                     AND p.estado=N'REFERENCIA' AND p.canonical_uuid=x.pessoa_uuid_publicado)
                 OR (x.resultado_publicacao=N'NOVA_IDENTIDADE'
                     AND p.estado=N'REFERENCIA' AND p.canonical_uuid=p.initial_uuid)
                 OR (x.resultado_publicacao=N'INDEFINIDA' AND p.estado=N'INDEFINIDA')
                THEN 0 ELSE 1 END AS needs_event
    INTO #dt10_leaders
    FROM propostas x
    JOIN identidade.pessoa_origem_progressiva p WITH(UPDLOCK,HOLDLOCK)
      ON p.pessoa_origem_id=x.pessoa_origem_id
    LEFT JOIN identidade.pessoa_origem_progressiva_evento e WITH(HOLDLOCK)
      ON e.pessoa_origem_id=x.pessoa_origem_id
     AND e.linkage_run_id=@linkage_run_id
    JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    WHERE x.origem_protegida=0 AND v.estado<>'SEM_PROPOSTA_VIGENTE'
      AND (v.estado<>'VIGENTE_NO_RUN' OR x.pessoa_observacao_id=v.representante_observacao_id);

    -- Mesmos guardas da procedure escalar, aplicados a TODAS as origens antes
    -- de escrever o primeiro evento. Replay do mesmo run retém a versão já emitida.
    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.resultado_publicacao IS NULL
           OR l.politica_publicacao_versao IS NULL
           OR LTRIM(RTRIM(l.politica_publicacao_versao))=N'')
        THROW 51805, 'DT-10: política/decisão de publicação ausente.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL
          AND l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
          AND (l.status_publicacao<>N'RESOLVIDO' OR l.pessoa_uuid_publicado IS NULL))
        THROW 51806, 'DT-10: associação exige UUID e status RESOLVIDO.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
          AND l.current_state=N'REFERENCIA'
          AND (l.current_uuid<>l.pessoa_uuid_publicado OR l.current_uuid IS NULL))
        THROW 51807, 'DT-10: linkage não pode trocar referência já estabelecida.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.needs_event=1 AND l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
          AND NOT EXISTS(
              SELECT 1 FROM identidade.cpf_ancora a WITH(HOLDLOCK)
              WHERE a.pessoa_uuid=l.pessoa_uuid_publicado)
          AND NOT EXISTS(
              SELECT 1 FROM identidade.pessoa_origem_progressiva p WITH(HOLDLOCK)
              WHERE p.pessoa_origem_id<>l.pessoa_origem_id AND p.estado=N'REFERENCIA'
                AND p.canonical_uuid=l.pessoa_uuid_publicado)
          AND NOT EXISTS(
              SELECT 1 FROM identidade.vinculo_fonte vf WITH(HOLDLOCK)
              WHERE vf.ativo=1 AND vf.status=N'RESOLVIDO'
                AND vf.pessoa_uuid=l.pessoa_uuid_publicado
                AND vf.metodo_resolucao IN(
                    N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                    N'CORRECAO_GOVERNADA')))
        THROW 51808, 'DT-10: destino probabilístico não é referência estabelecida.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND (l.status_publicacao<>N'RESOLVIDO'
               OR l.pessoa_uuid_publicado IS NULL
               OR (l.pessoa_uuid_publicado<>l.initial_uuid AND NOT EXISTS(
                  SELECT 1 FROM #stock2097_proposal p WHERE p.id=l.leader_observacao_id
                    AND p.kind=N'ESTOQUE_2097_GRUPO_COESO' AND p.destination_uuid=l.pessoa_uuid_publicado))))
        THROW 51809, 'DT-10: NOVA_IDENTIDADE somente promove o initial_uuid da origem.', 1;

    -- DT-10 V9: the lower nonmatch is NOT equivalent to no candidates.
    -- No operational producer emits this reason until a separate DT-15 gate.
    -- An explicit, versioned, content-addressed policy must authorize EACH
    -- leader; any mismatch aborts before the first ledger write.
    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO')
    BEGIN
        -- Snapshot bytes and metadata are invariant per policy row in this
        -- transaction. Materialize the SAME checks once per matched policy,
        -- rather than reparsing its LOB for every eligible origin. No cache
        -- crosses calls and duplicate/unused policy rows retain their semantics.
        SELECT CASE WHEN
                   HASHBYTES('SHA2_256',p.snapshot_bytes)<>p.snapshot_sha256
                   OR COALESCE(ISJSON(CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8),0)<>1
                   OR COALESCE(JSON_VALUE(CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.SchemaVersion'),N'')<>N'V9_FITTED_SNAPSHOT_V3'
                   OR COALESCE(JSON_VALUE(CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.CandidateGrouping.CandidateGrouping'),N'')<>N'BLIND_FS_COMPLETE_LINK_CANDIDATES'
                   OR LEN(COALESCE(JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.FitFingerprintSha256'),N''))<>64
                   OR TRY_CONVERT(BINARY(32),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.FitFingerprintSha256'),2) IS NULL
                   OR TRY_CONVERT(BINARY(32),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.FitFingerprintSha256'),2)<>p.fit_fingerprint
                   OR TRY_CONVERT(DECIMAL(18,8),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.Threshold')) IS NULL
                   OR TRY_CONVERT(DECIMAL(18,8),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.Threshold'))<>p.limiar_superior
                   OR EXISTS (SELECT 1 FROM OPENJSON(CONVERT(varchar(max),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8) WHERE [key]='GoldParentSnapshotSha256' AND type<>0)
            THEN 1 ELSE 0 END AS snapshot_invalido
        INTO #dt10_policy_snapshot_guard
        FROM #runner_policy p
        WHERE p.habilitada=1 AND EXISTS(
            SELECT 1 FROM #dt10_leaders l
            WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
              AND l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO'
              AND p.politica_versao=l.politica_publicacao_versao);
        IF EXISTS(SELECT 1 FROM #dt10_policy_snapshot_guard WHERE snapshot_invalido=1)
            THROW 51830, 'DT-10 V9: flag, modelo ATIVO, aprovacao DT-15 ou snapshot/fit divergem.', 1;

        IF EXISTS(
            SELECT 1 FROM #dt10_leaders l
            LEFT JOIN #runner_policy p
              ON p.politica_versao=l.politica_publicacao_versao AND p.habilitada=1
            LEFT JOIN identidade.modelo_linkage m WITH(HOLDLOCK)
              ON m.modelo_id=p.modelo_id

            -- The lower band is a claim about the SAME raw Rank/Resolve
            -- observation. Never trust the proposed publication reason alone:
            -- the strongest candidate and posterior must really be persisted.
            LEFT JOIN identidade.linkage_resultado r WITH(HOLDLOCK)
              ON r.linkage_run_id=@linkage_run_id
             AND r.pessoa_observacao_id=l.leader_observacao_id
            WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
              AND l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO'
              AND (r.linkage_resultado_id IS NULL
                   OR r.status<>N'NAO_RESOLVIDO'
                   OR r.melhor_candidato_uuid IS NULL
                   OR r.score_melhor IS NULL
                   OR r.score_melhor>=p.limiar_inferior
                   OR p.politica_versao IS NULL
                   OR p.modelo_id<>l.modelo_id OR p.modelo_versao<>l.modelo_versao
                   OR m.modelo_id IS NULL OR m.status<>N'RASCUNHO' OR m.versao<>p.modelo_versao
                   OR m.algoritmo_versao<>N'FELLEGI_SUNTER_DECISION_EVIDENCE_COMPOSITE_NOMINAL_V9'
                   OR NOT EXISTS (
                      SELECT 1 FROM #runner_scope s
                      WHERE s.run_id=@linkage_run_id AND s.model_id=p.modelo_id
                        AND s.snapshot_hash=p.snapshot_sha256 AND s.lower_threshold=p.limiar_inferior
                        AND s.upper_threshold=p.limiar_superior)
                   OR COALESCE(l.motivo_publicacao,N'')<>N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'
                   OR l.universo_referencia<>CONCAT(N'V9_SNAPSHOT_SHA256:',
                         CONVERT(VARCHAR(64),p.snapshot_sha256,2))
))
            THROW 51830, 'DT-10 V9: flag, modelo ATIVO, aprovacao DT-15 ou snapshot/fit divergem.', 1;

        -- The DT-15 approval must still match the CURRENT model and dossier,
        -- not merely an ID copied into a policy row.
        DECLARE @v9_modelo UNIQUEIDENTIFIER, @v9_fingerprint BINARY(32),
                @v9_atual BINARY(32), @v9_dossie BINARY(32),
                @v9_politica NVARCHAR(120);
        SELECT TOP(1) @v9_modelo=p.modelo_id,
                      @v9_fingerprint=p.modelo_fingerprint,
                      
                      @v9_politica=p.politica_versao
        FROM #dt10_leaders l
        JOIN #runner_policy p
          ON p.politica_versao=l.politica_publicacao_versao

        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO';
        IF EXISTS(SELECT 1 FROM #dt10_leaders l
                  WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
                    AND l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO'
                    AND (l.modelo_id<>@v9_modelo OR l.politica_publicacao_versao<>@v9_politica))
            THROW 51832, 'DT-10 V9: run mistura politicas ou modelos inferiores.', 1;
        EXEC auditoria.sp_calcular_fingerprint_modelo_linkage
             @modelo_id=@v9_modelo,@fingerprint=@v9_atual OUTPUT;
        IF @v9_atual IS NULL OR @v9_atual<>@v9_fingerprint
            THROW 51831, 'DT-10 V9: fingerprint do modelo mudou apos aprovacao.', 1;

    IF EXISTS (
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.proposal_reason=N'LIMIAR_INFERIOR_V9_GOVERNADO'
          AND NOT EXISTS (
            SELECT 1 FROM #runner_scope s
            JOIN #runner_evidence w ON w.run_id=s.run_id AND w.input_hash=s.study_input_hash
            JOIN identidade.linkage_resultado r ON r.linkage_run_id=s.run_id
                AND r.pessoa_observacao_id=w.observation_id
            JOIN identidade.modelo_linkage m ON m.modelo_id=r.modelo_id AND m.versao=r.modelo_versao
            WHERE s.run_id=@linkage_run_id AND w.observation_id=l.leader_observacao_id
              AND w.original_reason='ABAIXO_T_LINKAGE' AND w.original_status='NAO_RESOLVIDO'
              AND w.frame_hash IS NOT NULL AND w.snapshot_hash=s.snapshot_hash
              AND w.complete_frame=1 AND w.eligible_pass=1 AND w.candidates>0
              AND r.motivo=w.original_reason AND w.candidate=r.melhor_candidato_uuid AND w.score=r.score_melhor
              AND w.score>=0 AND w.score<s.lower_threshold
              AND r.status='NAO_RESOLVIDO' AND r.pessoa_uuid_resolvido IS NULL
              AND r.modelo_id=s.model_id AND m.status='RASCUNHO'
              AND l.politica_publicacao_versao='RUNNER_STOCK2097_DEV'
              AND l.universo_referencia=CONCAT('V9_SNAPSHOT_SHA256:',CONVERT(varchar(64),s.snapshot_hash,2))
              AND l.motivo_publicacao='NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'))
        THROW 51941,'Lower38 experimental witness inconsistent with ranked observation.',1;
    END;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND (l.raw_status<>N'NAO_RESOLVIDO' OR l.raw_motivo IS NULL
               OR (l.raw_motivo NOT LIKE N'SEM[_]CANDIDATO[_]%'
                   AND COALESCE(l.proposal_reason,N'') NOT IN(N'ESTOQUE_2097_ISOLADO',N'ESTOQUE_2097_GRUPO_COESO'))))
        THROW 51810, 'DT-10: NOVA_IDENTIDADE exige sem candidato ou V9 governado.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND (l.universo_referencia IS NULL OR LTRIM(RTRIM(l.universo_referencia))=N''))
        THROW 51811, 'DT-10: referência de universo completo ausente.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.current_state=N'REFERENCIA' AND l.current_uuid<>l.initial_uuid)
        THROW 51812, 'DT-10: referência estabelecida requer recomposição governada.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.current_state<>N'REFERENCIA' AND l.ultimo_destino_externo_uuid IS NOT NULL)
        THROW 51813, 'DT-10: associação externa histórica exige recomposição.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'INDEFINIDA'
          AND (l.pessoa_uuid_publicado IS NOT NULL
               OR l.status_publicacao NOT IN(N'NAO_RESOLVIDO',N'CONFLITO')))
        THROW 51814, 'DT-10: indefinição não pode escolher destino.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'INDEFINIDA'
          AND l.current_state=N'REFERENCIA')
        THROW 51815, 'DT-10: indefinição não pode apagar referência estabelecida.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND
              (l.resultado_publicacao IS NULL OR
               l.resultado_publicacao NOT IN(
                   N'ASSOCIACAO_EXISTENTE',N'NOVA_IDENTIDADE',N'INDEFINIDA')))
        THROW 51816, 'DT-10: resultado de publicação desconhecido.', 1;

    -- Todas as propostas passaram pelas guardas de integridade e DT-15.
    -- Escolher somente entre as versões confirmadas no corte. Para pendência,
    -- a linha de trabalho fornece apenas os metadados comuns de run/política.
    -- Nenhuma observação representa a origem pendente no evento ou no recibo.
    IF EXISTS(SELECT 1 FROM #vigencia WHERE estado='VIGENTE_NO_RUN' AND representante_observacao_id IS NULL)
        THROW 52990,'DT-10: representante de vigencia nao determinada.',1;
    ;WITH posicoes AS (
        SELECT l.pessoa_origem_id,l.leader_observacao_id,
               ROW_NUMBER() OVER(PARTITION BY l.pessoa_origem_id ORDER BY
                   CASE WHEN l.leader_observacao_id=v.representante_observacao_id THEN 0 ELSE 1 END,
                   l.leader_observacao_id) AS posicao
        FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    )
    DELETE l FROM #dt10_leaders l JOIN posicoes p ON p.pessoa_origem_id=l.pessoa_origem_id
        AND p.leader_observacao_id=l.leader_observacao_id WHERE p.posicao>1;

    -- A própria vigente com candidato rejeitado nunca usa o caminho de
    -- ausência para criar identidade. Preservar o motivo bruto e o destino
    -- ausente do caso V8 abaixo do limiar que já propunha INDEFINIDA.
    UPDATE v SET estado='CANDIDATO_SEM_ASSOCIACAO'
    FROM #vigencia v
    WHERE v.estado='VIGENTE_NO_RUN'
      AND NOT EXISTS (
          SELECT 1 FROM #stock2097_proposal p WHERE p.pessoa_origem_id=v.pessoa_origem_id
            AND p.id=v.representante_observacao_id
            AND NOT EXISTS(SELECT 1 FROM #runner_members m WHERE m.pessoa_origem_id=p.pessoa_origem_id
                AND NOT EXISTS(SELECT 1 FROM #stock2097_proposal all_versions
                    WHERE all_versions.id=m.pessoa_observacao_id AND all_versions.kind=p.kind
                      AND all_versions.destination_uuid=p.destination_uuid)))
      AND EXISTS(
          SELECT 1 FROM #runner_members m
          JOIN identidade.linkage_resultado r ON r.linkage_run_id=m.linkage_run_id
              AND r.pessoa_observacao_id=m.pessoa_observacao_id
          WHERE m.linkage_run_id=@linkage_run_id AND m.pessoa_origem_id=v.pessoa_origem_id
            AND r.resultado_publicacao IN(N'NOVA_IDENTIDADE',N'INDEFINIDA')
            AND r.pessoa_uuid_resolvido IS NULL
            AND (r.melhor_candidato_uuid IS NOT NULL OR r.segundo_candidato_uuid IS NOT NULL)
            AND NOT EXISTS (
                SELECT 1 FROM #dt10_leaders l
                WHERE l.pessoa_origem_id=v.pessoa_origem_id
                  AND l.leader_observacao_id=v.representante_observacao_id
                  AND l.resultado_publicacao='NOVA_IDENTIDADE'
                  AND l.proposal_reason='LIMIAR_INFERIOR_V9_GOVERNADO'
                  AND l.current_state<>'REFERENCIA' AND l.ultimo_destino_externo_uuid IS NULL
                  AND EXISTS (SELECT 1 FROM #runner_members c WHERE c.linkage_run_id=@linkage_run_id
                        AND c.pessoa_origem_id=l.pessoa_origem_id AND c.pessoa_observacao_id=l.leader_observacao_id)
                  AND NOT EXISTS (
                    SELECT 1 FROM #runner_members c
                    WHERE c.linkage_run_id=@linkage_run_id AND c.pessoa_origem_id=l.pessoa_origem_id
                      AND NOT EXISTS (
                        SELECT 1 FROM #runner_scope s
                        JOIN #runner_evidence w ON w.run_id=s.run_id AND w.input_hash=s.study_input_hash
                        JOIN identidade.linkage_resultado b ON b.linkage_run_id=w.run_id AND b.pessoa_observacao_id=w.observation_id
                        JOIN #dt10_rows x ON x.linkage_resultado_id=b.linkage_resultado_id
                        WHERE s.run_id=c.linkage_run_id AND w.observation_id=c.pessoa_observacao_id
                          AND x.pessoa_origem_id=c.pessoa_origem_id AND x.protegido=0
                          AND w.original_status='NAO_RESOLVIDO' AND w.original_reason='ABAIXO_T_LINKAGE'
                          AND w.snapshot_hash=s.snapshot_hash AND w.frame_hash IS NOT NULL
                          AND w.complete_frame=1 AND w.eligible_pass=1 AND w.candidates>0
                          AND b.melhor_candidato_uuid=w.candidate AND b.score_melhor=w.score
                          AND w.score>=0 AND w.score<s.lower_threshold
                          AND b.modelo_id=l.modelo_id AND b.modelo_versao=l.modelo_versao
                          AND b.status='NAO_RESOLVIDO' AND b.pessoa_uuid_resolvido IS NULL
                          AND b.motivo=w.original_reason AND x.proposal_reason='LIMIAR_INFERIOR_V9_GOVERNADO'
                          AND b.resultado_publicacao='NOVA_IDENTIDADE' AND b.status_publicacao='RESOLVIDO'
                          AND b.pessoa_uuid_publicado=l.initial_uuid AND b.motivo_publicacao=l.motivo_publicacao
                          AND b.politica_publicacao_versao=l.politica_publicacao_versao
                          AND b.universo_referencia=l.universo_referencia)))
);

    UPDATE l SET needs_event=CASE WHEN l.current_state IN(N'REFERENCIA',N'INDEFINIDA') OR l.replay_version IS NOT NULL THEN 0 ELSE 1 END,
        resultado_publicacao=N'INDEFINIDA',status_publicacao=N'NAO_RESOLVIDO',pessoa_uuid_publicado=NULL
    FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    WHERE v.estado<>'VIGENTE_NO_RUN';

    -- Composição e GOLD usam o applock por UUID; adquirir uma vez por referência
    -- DISTINTA em ordem estável. O ledger e os updates abaixo são integralmente
    -- set-based; não há cursor/procedure escalar por pessoa_origem.
    SELECT DISTINCT pessoa_uuid_publicado AS target_uuid
    INTO #dt10_references
    FROM #dt10_leaders
    WHERE needs_event=1 AND pessoa_uuid_publicado IS NOT NULL;

    DECLARE @last_uuid UNIQUEIDENTIFIER=NULL, @next_uuid UNIQUEIDENTIFIER,
            @reference_lock INT, @resource NVARCHAR(255);
    WHILE 1=1
    BEGIN
        SELECT TOP(1) @next_uuid=target_uuid
        FROM #dt10_references
        WHERE @last_uuid IS NULL OR target_uuid>@last_uuid
        ORDER BY target_uuid;
        IF @@ROWCOUNT=0 BREAK;

        SET @resource=N'JORNADA:COMPOSICAO:REF:'+LOWER(CONVERT(NVARCHAR(36),@next_uuid));
        EXEC @reference_lock=sys.sp_getapplock
            @Resource=@resource,@LockMode=N'Exclusive',
            @LockOwner=N'Transaction',@LockTimeout=30000;
        IF @reference_lock<0
            THROW 51817, 'DT-10: falha no lock da referência para composição.', 1;
        SET @last_uuid=@next_uuid;
    END;

    DECLARE @now DATETIMEOFFSET(7)=TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00');

    INSERT identidade.pessoa_origem_progressiva_evento(
        evento_id,pessoa_origem_id,versao,tipo,estado,canonical_uuid,
        expected_version,resultado,target_uuid,evidencia_referencia,
        politica_versao,modelo_versao,universo_referencia,completo,
        ocorrido_em,linkage_run_id)
    SELECT NEWID(),l.pessoa_origem_id,l.current_version+1,'RESOLUCAO',
           CASE WHEN l.resultado_publicacao=N'INDEFINIDA' THEN 'INDEFINIDA' ELSE 'REFERENCIA' END,
           CASE WHEN l.resultado_publicacao=N'INDEFINIDA' THEN NULL ELSE l.pessoa_uuid_publicado END,
           l.current_version,l.resultado_publicacao,
           CASE WHEN l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                  THEN l.pessoa_uuid_publicado ELSE NULL END,
           CASE WHEN v.estado<>'VIGENTE_NO_RUN'
                THEN CONCAT(N'LINKAGE_RUN:',@linkage_run_id,N':VIGENCIA:',v.estado,N':ORIGEM:',l.pessoa_origem_id)
                ELSE CONCAT(N'LINKAGE_RUN:',@linkage_run_id,N':OBS:',l.leader_observacao_id) END,
           l.politica_publicacao_versao,
           CONCAT(N'LINKAGE:',CONVERT(NVARCHAR(36),l.modelo_id),
                  N':V',CONVERT(NVARCHAR(12),l.modelo_versao)),
           l.universo_referencia,1,@now,@linkage_run_id
    FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    WHERE l.needs_event=1;

    UPDATE p
       SET canonical_uuid=CASE WHEN l.resultado_publicacao=N'INDEFINIDA'
                               THEN NULL ELSE l.pessoa_uuid_publicado END,
           estado=CASE WHEN l.resultado_publicacao=N'INDEFINIDA' THEN 'INDEFINIDA' ELSE 'REFERENCIA' END,
           versao=l.current_version+1,
           ultima_resolucao_em=@now,
           ultimo_destino_externo_uuid=CASE
             WHEN l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                   AND l.pessoa_uuid_publicado<>l.initial_uuid THEN l.pessoa_uuid_publicado
             WHEN l.resultado_publicacao=N'NOVA_IDENTIDADE' THEN NULL
             ELSE p.ultimo_destino_externo_uuid END,
           atualizado_em=@now
    FROM identidade.pessoa_origem_progressiva p
    JOIN #dt10_leaders l ON l.pessoa_origem_id=p.pessoa_origem_id
    WHERE l.needs_event=1;

    -- Materializar vínculos anteriores antes de publicar o run. A view
    -- corrente seleciona apenas linkage_run PUBLICADO e vínculos protegidos.
    SELECT x.pessoa_observacao_id,c.pessoa_uuid,c.status,c.motivo
    INTO #anteriores
    FROM #dt10_rows x JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.v_vinculo_corrente c ON c.pessoa_observacao_id=x.pessoa_observacao_id
    WHERE v.estado<>'VIGENTE_NO_RUN' AND c.status=N'RESOLVIDO' AND c.pessoa_uuid IS NOT NULL;

    -- Uma precedência individual mantém o controle sobre a origem. Mesmo
    -- quando o ledger probabilístico não é atingível, nenhuma irmã nova
    -- pode conservar uma proposta positiva proveniente de um corte pendente.
    UPDATE r SET
        resultado_publicacao=IIF(a.pessoa_uuid IS NULL,N'INDEFINIDA',N'ASSOCIACAO_EXISTENTE'),
        pessoa_uuid_publicado=a.pessoa_uuid,
        status_publicacao=COALESCE(a.status,IIF(r.status=N'CONFLITO',N'CONFLITO',N'NAO_RESOLVIDO')),
        motivo_publicacao=COALESCE(a.motivo,CONCAT(N'VIGENCIA_',v.estado))
    FROM #dt10_rows x JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=x.linkage_resultado_id
    LEFT JOIN #anteriores a ON a.pessoa_observacao_id=x.pessoa_observacao_id
    WHERE x.protegido=0 AND v.estado<>'VIGENTE_NO_RUN'
      AND EXISTS(SELECT 1 FROM #dt10_rows y WHERE y.pessoa_origem_id=x.pessoa_origem_id AND y.protegido=1);
    -- A observação líder conserva sua decisão derivada do score. As demais
    -- observações da origem recebem somente a referência efetivamente publicada.
    UPDATE r
       SET progressiva_versao=COALESCE(e.versao,p.versao),
           resultado_publicacao=CASE
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN IIF(a.pessoa_uuid IS NULL,N'INDEFINIDA',N'ASSOCIACAO_EXISTENTE')
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.resultado_publicacao
             WHEN p.estado=N'REFERENCIA' THEN N'ASSOCIACAO_EXISTENTE' ELSE N'INDEFINIDA' END,
           pessoa_uuid_publicado=CASE
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN a.pessoa_uuid
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.pessoa_uuid_publicado
             WHEN p.estado=N'REFERENCIA' THEN p.canonical_uuid ELSE NULL END,
           status_publicacao=CASE
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN COALESCE(a.status,IIF(r.status=N'CONFLITO',N'CONFLITO',N'NAO_RESOLVIDO'))
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.status_publicacao
             WHEN p.estado=N'REFERENCIA' THEN N'RESOLVIDO'
             WHEN r.status=N'CONFLITO' THEN N'CONFLITO' ELSE N'NAO_RESOLVIDO' END,
           motivo_publicacao=CASE
             WHEN v.estado=N'CANDIDATO_SEM_ASSOCIACAO' AND r.pessoa_observacao_id=v.representante_observacao_id
                  AND r.resultado_publicacao=N'INDEFINIDA' AND a.pessoa_uuid IS NULL THEN r.motivo_publicacao
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN COALESCE(a.motivo,CONCAT(N'VIGENCIA_',v.estado))
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.motivo_publicacao
             WHEN p.estado=N'REFERENCIA' THEN N'REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM'
             ELSE N'INDEFINICAO_PROGRESSIVA_PROPAGADA_NA_ORIGEM' END
    FROM identidade.linkage_resultado r
    JOIN silver.pessoa_observacao po
      ON po.pessoa_observacao_id=r.pessoa_observacao_id
    JOIN #dt10_leaders l ON l.pessoa_origem_id=po.pessoa_origem_id
    JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    LEFT JOIN #anteriores a ON a.pessoa_observacao_id=r.pessoa_observacao_id
    JOIN identidade.pessoa_origem_progressiva p
      ON p.pessoa_origem_id=l.pessoa_origem_id
    LEFT JOIN identidade.pessoa_origem_progressiva_evento e
      ON e.pessoa_origem_id=l.pessoa_origem_id AND e.linkage_run_id=@linkage_run_id
    WHERE r.linkage_run_id=@linkage_run_id;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        JOIN identidade.linkage_resultado r
          ON r.linkage_run_id=@linkage_run_id
         AND r.pessoa_observacao_id=l.leader_observacao_id
        WHERE r.progressiva_versao IS NULL)
        THROW 51821, 'DT-10: origem sem versão progressiva após publicação em lote.', 1;

    INSERT identidade.linkage_run_decisao_origem(linkage_run_id,pessoa_origem_id,estado,representante_observacao_id,progressiva_versao)
    SELECT @linkage_run_id,l.pessoa_origem_id,v.estado,
           CASE WHEN v.estado='VIGENTE_NO_RUN' THEN v.representante_observacao_id END,p.versao
    FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=l.pessoa_origem_id;
END;
GO
GRANT EXECUTE ON runner_dev.publish_stock2097 TO runner_threshold_consumer;
GO
