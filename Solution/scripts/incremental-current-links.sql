-- Private, disposable evidence session. Keep all destinations until the latest
-- published result per observation has been selected, including abstentions.
CREATE TABLE #latest(pessoa_observacao_id bigint PRIMARY KEY, pessoa_uuid_publicado uniqueidentifier NULL, status_publicacao nvarchar(30) COLLATE DATABASE_DEFAULT);
CREATE TABLE #active(pessoa_observacao_id bigint, pessoa_uuid uniqueidentifier NULL, metodo_resolucao nvarchar(40) COLLATE DATABASE_DEFAULT, status nvarchar(30) COLLATE DATABASE_DEFAULT, protected bit);
CREATE CLUSTERED INDEX ix_active ON #active(pessoa_observacao_id);
CREATE TABLE #current(pessoa_observacao_id bigint, pessoa_uuid uniqueidentifier NULL, metodo_resolucao nvarchar(40) COLLATE DATABASE_DEFAULT, status nvarchar(30) COLLATE DATABASE_DEFAULT);
CREATE CLUSTERED INDEX ix_current ON #current(pessoa_observacao_id);
SET TRANSACTION ISOLATION LEVEL SNAPSHOT;
BEGIN TRANSACTION;

INSERT INTO #latest(pessoa_observacao_id,pessoa_uuid_publicado,status_publicacao)
SELECT pessoa_observacao_id,pessoa_uuid_publicado,status_publicacao
FROM (
 SELECT r.pessoa_observacao_id,r.pessoa_uuid_publicado,r.status_publicacao,
        ROW_NUMBER() OVER (PARTITION BY r.pessoa_observacao_id
            ORDER BY lr.publicado_em DESC,lr.iniciado_em DESC,lr.linkage_run_id DESC) AS position
 FROM identidade.linkage_resultado r
 JOIN identidade.linkage_run lr ON lr.linkage_run_id=r.linkage_run_id
 WHERE lr.status=N'PUBLICADO' AND r.resultado_publicacao IS NOT NULL
   AND r.status_publicacao IS NOT NULL AND r.publicado_em IS NOT NULL
) ranked WHERE position=1;


INSERT INTO #active(pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status,protected)
SELECT pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status,
       CASE WHEN metodo_resolucao IN (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                                     N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO') THEN 1 ELSE 0 END protected
FROM identidade.vinculo_fonte WHERE ativo=1;

INSERT INTO #current(pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status)
SELECT b.pessoa_observacao_id,b.pessoa_uuid,b.metodo_resolucao,b.status
FROM #active b
WHERE b.protected=1 OR NOT EXISTS (SELECT 1 FROM #latest p WHERE p.pessoa_observacao_id=b.pessoa_observacao_id)
UNION ALL
SELECT p.pessoa_observacao_id,p.pessoa_uuid_publicado,N'LINKAGE_PROBABILISTICO',p.status_publicacao
FROM #latest p
WHERE NOT EXISTS (SELECT 1 FROM #active b WHERE b.pessoa_observacao_id=p.pessoa_observacao_id AND b.protected=1);

-- A resolved origin can project its last complete reference onto otherwise
-- unassigned observations. The raw per-observation ranking above stays intact.
WITH origin_reference AS (
    SELECT o.pessoa_observacao_id, p.canonical_uuid
    FROM silver.pessoa_observacao o
    JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=o.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva_evento e
      ON e.pessoa_origem_id=p.pessoa_origem_id AND e.versao=p.versao AND e.canonical_uuid=p.canonical_uuid
    WHERE p.estado=N'REFERENCIA' AND e.estado=N'REFERENCIA' AND e.completo=1
      AND (e.linkage_run_id IS NULL OR EXISTS (
          SELECT 1 FROM identidade.linkage_run r WHERE r.linkage_run_id=e.linkage_run_id AND r.status=N'PUBLICADO'))
)
UPDATE #current SET pessoa_uuid=ref.canonical_uuid, metodo_resolucao=N'PROPAGACAO_NA_ORIGEM', status=N'RESOLVIDO'
FROM origin_reference ref
WHERE ref.pessoa_observacao_id=#current.pessoa_observacao_id
  AND #current.pessoa_uuid IS NULL AND #current.status IN (N'NAO_RESOLVIDO',N'CONFLITO')
  AND #current.metodo_resolucao IN (N'PENDENTE_PROBABILISTICO',N'LINKAGE_PROBABILISTICO');
