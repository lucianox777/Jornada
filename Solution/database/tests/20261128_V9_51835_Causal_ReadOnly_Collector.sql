-- GOV-V9-51835-INVESTIGACAO-CAUSAL-20261128
-- Private, read-only collector. Run only after the FULL transaction has rolled
-- back and before the disposable database is destroyed. The JSON contains
-- protected identifiers and raw attributes and MUST remain in the private root.
-- SQLCMD variables are admitted only by the guarded shell caller, as canonical
-- lower-case GUIDs. This file performs no operational or tempdb writes.
SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @attempt uniqueidentifier=TRY_CONVERT(uniqueidentifier,N'$(Attempt)');
DECLARE @run uniqueidentifier=TRY_CONVERT(uniqueidentifier,N'$(Run)');
DECLARE @definition nvarchar(max)=OBJECT_DEFINITION(
    OBJECT_ID(N'identidade.sp_publicar_resolucao_progressiva_linkage_lote',N'P'));
DECLARE @predicate_classification nvarchar(80)=CASE
    WHEN CHARINDEX(N'JOIN #dt10_rows origin_row',@definition)>0
     AND CHARINDEX(N'origin_row.pessoa_origem_id=l.pessoa_origem_id',@definition)>0
      THEN N'ALL_ORIGIN_VERSIONS_20261026'
    WHEN CHARINDEX(N'r.pessoa_observacao_id=l.leader_observacao_id',@definition)>0
      THEN N'LEADER_ONLY_20261029'
    ELSE N'UNCLASSIFIED'
END;

IF @attempt IS NULL OR @run IS NULL
   OR LOWER(CONVERT(nvarchar(36),@attempt))<>N'$(Attempt)'
   OR LOWER(CONVERT(nvarchar(36),@run))<>N'$(Run)'
   OR DB_NAME() COLLATE Latin1_General_100_BIN2 <>
      N'JornadaV9Dev_'+REPLACE(N'$(Attempt)',N'-',N'')
   OR NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0
       AND name=N'Jornada.EnvironmentProfile'
       AND CONVERT(nvarchar(200),value) COLLATE Latin1_General_100_BIN2=N'Development')
   OR NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0
       AND name=N'Jornada.V9.DevAttempt'
       AND CONVERT(nvarchar(200),value) COLLATE Latin1_General_100_BIN2=N'$(Attempt)')
    THROW 52991,'V9_51835_CAUSAL_DISPOSABLE_SQL_REQUIRED',1;

IF @definition IS NULL
    THROW 52992,'V9_51835_CAUSAL_PROCEDURE_MISSING',1;

IF @predicate_classification=N'UNCLASSIFIED' OR
   HASHBYTES('SHA2_256',CONVERT(varbinary(max),@definition)) <> CASE @predicate_classification
       WHEN N'ALL_ORIGIN_VERSIONS_20261026' THEN 0xb152c3d523d3fc460dd72e35ce4120ae78e6afc12ff955367b506ce49b849cea
       WHEN N'LEADER_ONLY_20261029' THEN 0xd9662c0582a961171a797b4809a486c0b3dbec1bb6e276c6f5264f9ac9cb5224 END
    THROW 52995,'V9_51835_CAUSAL_PREDICATE_UNCLASSIFIED',1;

SET TRANSACTION ISOLATION LEVEL SNAPSHOT;
BEGIN TRANSACTION;

IF (SELECT COUNT_BIG(*) FROM identidade.linkage_run)<>1
   OR NOT EXISTS(
       SELECT 1 FROM identidade.linkage_run
       WHERE linkage_run_id=@run
         AND solicitado_por=N'V9_DEV_E2E_FULL_DIAGNOSTIC'
         AND tipo_run=N'FULL' AND modelo_versao=9 AND status=N'FALHOU'
         AND registros_elegiveis=avaliados AND avaliados>0)
   OR (SELECT COUNT_BIG(*) FROM identidade.linkage_run_item WHERE linkage_run_id=@run)
      <> (SELECT registros_elegiveis FROM identidade.linkage_run WHERE linkage_run_id=@run)
   OR (SELECT COUNT_BIG(*) FROM identidade.linkage_resultado WHERE linkage_run_id=@run)
      <> (SELECT registros_elegiveis FROM identidade.linkage_run WHERE linkage_run_id=@run)
    THROW 52993,'V9_51835_CAUSAL_FAILED_FULL_REQUIRED',1;

-- The failure happened inside the SERIALIZABLE publication transaction. These
-- predicates prove that its provisional publication columns and ledger events
-- are absent after rollback; the values below are therefore reconstructions.
IF EXISTS(
       SELECT 1 FROM identidade.linkage_resultado
       WHERE linkage_run_id=@run AND (
           resultado_publicacao IS NOT NULL OR pessoa_uuid_publicado IS NOT NULL
           OR status_publicacao IS NOT NULL OR motivo_publicacao IS NOT NULL
           OR politica_publicacao_versao IS NOT NULL OR universo_referencia IS NOT NULL
           OR publicado_em IS NOT NULL OR progressiva_versao IS NOT NULL))
   OR EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva_evento WHERE linkage_run_id=@run)
    THROW 52994,'V9_51835_CAUSAL_ROLLBACK_NOT_PROVEN',1;

;WITH context AS (
    SELECT r.linkage_resultado_id,r.pessoa_observacao_id,r.linkage_run_id,
           po.pessoa_origem_id,po.versao_interna,
           r.status AS raw_status,r.motivo AS raw_reason,
           r.melhor_candidato_uuid,r.score_melhor,
           r.segundo_candidato_uuid,r.score_segundo,r.margem,
           r.pessoa_uuid_resolvido,
           r.resultado_publicacao AS persisted_publication_result,
           r.pessoa_uuid_publicado AS persisted_publication_uuid,
           r.status_publicacao AS persisted_publication_status,
           r.motivo_publicacao AS persisted_publication_reason,
           p.initial_uuid,p.canonical_uuid,p.estado AS progressive_state,
           p.versao AS progressive_version,p.ultimo_destino_externo_uuid,
           protected_link.metodo_resolucao AS protected_method,
           protected_link.status AS protected_status,
           CASE WHEN protected_link.metodo_resolucao IS NOT NULL THEN 1 ELSE 0 END AS protected,
           CASE WHEN r.pessoa_uuid_resolvido IS NOT NULL AND (
                EXISTS(SELECT 1 FROM identidade.cpf_ancora a
                       WHERE a.pessoa_uuid=r.pessoa_uuid_resolvido)
                OR EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva px
                          WHERE px.estado=N'REFERENCIA'
                            AND px.canonical_uuid=r.pessoa_uuid_resolvido)
                OR EXISTS(SELECT 1 FROM identidade.vinculo_fonte vx
                          WHERE vx.ativo=1 AND vx.status=N'RESOLVIDO'
                            AND vx.pessoa_uuid=r.pessoa_uuid_resolvido
                            AND vx.metodo_resolucao IN(
                              N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                              N'CORRECAO_GOVERNADA'))
                ) THEN 1 ELSE 0 END AS established_destination
    FROM identidade.linkage_resultado r
    JOIN silver.pessoa_observacao po
      ON po.pessoa_observacao_id=r.pessoa_observacao_id
    JOIN identidade.pessoa_origem_progressiva p
      ON p.pessoa_origem_id=po.pessoa_origem_id
    OUTER APPLY(
        SELECT TOP(1) vf.metodo_resolucao,vf.status
        FROM identidade.vinculo_fonte vf
        WHERE vf.pessoa_observacao_id=r.pessoa_observacao_id AND vf.ativo=1
          AND vf.metodo_resolucao IN(
            N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
            N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')
        ORDER BY vf.vinculo_id DESC
    ) protected_link
    WHERE r.linkage_run_id=@run
), provisional AS (
    SELECT c.*,
           CASE
             WHEN c.protected_method IS NOT NULL THEN N'INDEFINIDA'
             WHEN c.progressive_state=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL
               THEN N'ASSOCIACAO_EXISTENTE'
             WHEN c.raw_status=N'RESOLVIDO' AND c.established_destination=1
               THEN N'ASSOCIACAO_EXISTENTE'
             WHEN c.raw_status=N'NAO_RESOLVIDO'
              AND c.raw_reason LIKE N'SEM[_]CANDIDATO[_]%'
              AND c.pessoa_origem_id IS NOT NULL AND c.initial_uuid IS NOT NULL
              AND c.ultimo_destino_externo_uuid IS NULL THEN N'NOVA_IDENTIDADE'
             ELSE N'INDEFINIDA'
           END AS reconstructed_publication_result,
           CASE
             WHEN c.protected_method IS NOT NULL THEN NULL
             WHEN c.progressive_state=N'REFERENCIA' AND c.canonical_uuid IS NOT NULL
               THEN c.canonical_uuid
             WHEN c.raw_status=N'RESOLVIDO' AND c.established_destination=1
               THEN c.pessoa_uuid_resolvido
             WHEN c.raw_status=N'NAO_RESOLVIDO'
              AND c.raw_reason LIKE N'SEM[_]CANDIDATO[_]%'
              AND c.pessoa_origem_id IS NOT NULL AND c.initial_uuid IS NOT NULL
              AND c.ultimo_destino_externo_uuid IS NULL THEN c.initial_uuid
             ELSE NULL
           END AS reconstructed_publication_uuid
    FROM context c
), ranked AS (
    SELECT p.*,
           ROW_NUMBER() OVER(PARTITION BY p.pessoa_origem_id
             ORDER BY p.versao_interna DESC,p.pessoa_observacao_id DESC) AS leader_order,
           MAX(p.protected) OVER(PARTITION BY p.pessoa_origem_id) AS protected_origin
    FROM provisional p
), affected AS (
    SELECT DISTINCT leader.pessoa_origem_id
    FROM ranked leader
    WHERE leader.leader_order=1 AND leader.protected_origin=0
      AND leader.reconstructed_publication_result=N'NOVA_IDENTIDADE'
      AND leader.raw_reason LIKE N'SEM[_]CANDIDATO[_]%'
      AND NOT EXISTS(
          SELECT 1 FROM identidade.pessoa_origem_progressiva_evento e
          WHERE e.pessoa_origem_id=leader.pessoa_origem_id
            AND e.linkage_run_id=@run)
      AND EXISTS(
          SELECT 1 FROM ranked origin_row
          WHERE origin_row.pessoa_origem_id=leader.pessoa_origem_id
            AND (@predicate_classification=N'ALL_ORIGIN_VERSIONS_20261026'
              OR (@predicate_classification=N'LEADER_ONLY_20261029'
                AND origin_row.pessoa_observacao_id=leader.pessoa_observacao_id))
            AND (origin_row.melhor_candidato_uuid IS NOT NULL
              OR origin_row.segundo_candidato_uuid IS NOT NULL
              OR origin_row.pessoa_uuid_resolvido IS NOT NULL))
), evidence AS (
    SELECT x.*,
           g.codigo AS manager,b.nome_arquivo AS package_name,
           po.codigo_pessoa_origem AS opaque_person_id,
           po.nome_completo,po.data_nascimento,po.nome_mae,po.source_as_of,
           JSON_QUERY(COALESCE((
             SELECT pa.atributo_codigo AS code,
                    pa.atributo_instancia_chave AS instanceKey,pa.valor AS value,
                    pa.status_evidencia AS evidenceStatus
             FROM silver.pessoa_atributo_observacao pa
             WHERE pa.pessoa_observacao_id=x.pessoa_observacao_id
               AND pa.atributo_codigo IN(
                 N'TELEFONE_CONTATO',N'EMAIL_CONTATO',N'NOME_SOCIAL')
             ORDER BY pa.atributo_codigo,pa.atributo_instancia_chave,
                      pa.pessoa_atributo_observacao_id
             FOR JSON PATH
           ),N'[]')) AS transversal_attributes
    FROM ranked x
    JOIN affected a ON a.pessoa_origem_id=x.pessoa_origem_id
    JOIN silver.pessoa_observacao po
      ON po.pessoa_observacao_id=x.pessoa_observacao_id
    JOIN ref.gestor g ON g.gestor_id=po.gestor_id
    JOIN ingestao.lote l ON l.lote_id=po.lote_id
    JOIN bronze.entrega_arquivo b ON b.entrega_id=l.entrega_id
), candidate_ids AS (
    SELECT melhor_candidato_uuid AS candidate_uuid FROM evidence
    UNION SELECT segundo_candidato_uuid FROM evidence
    UNION SELECT pessoa_uuid_resolvido FROM evidence
    UNION SELECT reconstructed_publication_uuid FROM evidence
), candidate_truth AS (
    SELECT DISTINCT candidate_ids.candidate_uuid,g.codigo AS manager,
           b.nome_arquivo AS package_name,po.codigo_pessoa_origem AS opaque_person_id
    FROM candidate_ids
    JOIN silver.pessoa_observacao po ON EXISTS(
        SELECT 1 FROM identidade.pessoa_origem_progressiva p
        WHERE p.pessoa_origem_id=po.pessoa_origem_id
          AND (p.initial_uuid=candidate_ids.candidate_uuid
            OR p.canonical_uuid=candidate_ids.candidate_uuid))
      OR EXISTS(
        SELECT 1 FROM identidade.v_vinculo_corrente vc
        WHERE vc.pessoa_observacao_id=po.pessoa_observacao_id
          AND vc.pessoa_uuid=candidate_ids.candidate_uuid)
    JOIN ref.gestor g ON g.gestor_id=po.gestor_id
    JOIN ingestao.lote l ON l.lote_id=po.lote_id
    JOIN bronze.entrega_arquivo b ON b.entrega_id=l.entrega_id
    WHERE candidate_ids.candidate_uuid IS NOT NULL
), records AS (
    SELECT 0 AS record_type,CAST(0 AS bigint) AS origin_sort,
           0 AS version_sort,N'' AS reference_sort,
           N'META '+(
    SELECT N'V9_51835_CAUSAL_PRIVATE_V1' AS schemaVersion,
           LOWER(CONVERT(nvarchar(36),@attempt)) AS attemptId,
           LOWER(CONVERT(nvarchar(36),@run)) AS runId,
           N'AFTER_SERIALIZABLE_ROLLBACK_BEFORE_DISPOSAL' AS collectionPoint,
           N'RECONSTRUCTED_FROM_PERSISTED_RAW_RESULTS' AS publicationEvidence,
           CONVERT(varchar(64),HASHBYTES('SHA2_256',CONVERT(varbinary(max),@definition)),2)
             AS procedureDefinitionSha256Utf16Le,
           @definition AS procedureObjectDefinition,
           @predicate_classification AS installedPredicateClassification,
           (SELECT COUNT_BIG(*) FROM affected) AS affectedOriginCount,
           (SELECT COUNT_BIG(*) FROM evidence) AS affectedVersionCount
    FOR JSON PATH, WITHOUT_ARRAY_WRAPPER, INCLUDE_NULL_VALUES) AS record
    UNION ALL
    SELECT 1,0,0,LOWER(CONVERT(nvarchar(36),c.candidate_uuid))+N'|'+c.manager+N'|'+
           c.package_name+N'|'+c.opaque_person_id,
           N'REF '+(SELECT LOWER(CONVERT(nvarchar(36),c.candidate_uuid)) AS candidateUuid,
                           c.manager,c.package_name AS package,c.opaque_person_id AS opaque
                    FOR JSON PATH, WITHOUT_ARRAY_WRAPPER, INCLUDE_NULL_VALUES)
    FROM candidate_truth c
    UNION ALL
    SELECT 2,e.pessoa_origem_id,e.leader_order,N'',
           N'ROW '+(SELECT e.pessoa_observacao_id AS observationId,
                    e.pessoa_origem_id AS originId,e.versao_interna AS version,
                    e.leader_order AS leaderOrder,e.manager,e.package_name AS package,
                    e.opaque_person_id AS opaque,e.raw_status AS rawStatus,
                    e.raw_reason AS rawReason,
                    LOWER(CONVERT(nvarchar(36),e.melhor_candidato_uuid)) AS bestCandidateUuid,
                    e.score_melhor AS bestScore,
                    LOWER(CONVERT(nvarchar(36),e.segundo_candidato_uuid)) AS secondCandidateUuid,
                    e.score_segundo AS secondScore,e.margem AS margin,
                    LOWER(CONVERT(nvarchar(36),e.pessoa_uuid_resolvido)) AS selectedCandidateUuid,
                    e.persisted_publication_result AS persistedPublicationResult,
                    LOWER(CONVERT(nvarchar(36),e.persisted_publication_uuid)) AS persistedPublicationUuid,
                    e.persisted_publication_status AS persistedPublicationStatus,
                    e.persisted_publication_reason AS persistedPublicationReason,
                    e.reconstructed_publication_result AS reconstructedPublicationResult,
                    LOWER(CONVERT(nvarchar(36),e.reconstructed_publication_uuid)) AS reconstructedPublicationUuid,
                    e.progressive_state AS progressiveState,e.progressive_version AS progressiveVersion,
                    e.protected_origin AS protectedOrigin,e.protected AS protectedVersion,
                    e.manager AS truthManager,e.package_name AS truthPackage,
                    e.opaque_person_id AS truthOpaque,e.nome_completo AS fullName,
                    CONVERT(char(10),e.data_nascimento,23) AS birthDate,
                    e.nome_mae AS motherName,e.source_as_of AS sourceAsOf,
                    JSON_QUERY(e.transversal_attributes) AS transversalAttributes
             FOR JSON PATH, WITHOUT_ARRAY_WRAPPER, INCLUDE_NULL_VALUES)
    FROM evidence e
)
SELECT record FROM records
ORDER BY record_type,origin_sort,version_sort,reference_sort;

COMMIT TRANSACTION;
