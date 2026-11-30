-- Observação privada, somente leitura, após o FULL e antes do descarte.
SET NOCOUNT ON;
DECLARE @attempt uniqueidentifier=CONVERT(uniqueidentifier,N'$(Attempt)');
IF DB_NAME() COLLATE Latin1_General_100_BIN2 <> N'JornadaV9Dev_'+REPLACE(N'$(Attempt)',N'-',N'')
    OR NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.V9.DevAttempt'
        AND CONVERT(uniqueidentifier,value)=@attempt)
    OR NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile'
        AND CONVERT(nvarchar(64),value) COLLATE Latin1_General_100_BIN2=N'Development')
    OR OBJECT_ID(N'identidade.fn_vigencia_publicacao_linkage',N'IF') IS NULL
    THROW 52991,'D collector requires the isolated attempt and D schema.',1;

SELECT COALESCE(CONVERT(nvarchar(max),(SELECT LOWER(CONVERT(char(36),r.linkage_run_id)) AS runId,r.status,
    (SELECT COUNT_BIG(DISTINCT s.pessoa_origem_id) FROM identidade.linkage_run_item i
        JOIN silver.pessoa_observacao s ON s.pessoa_observacao_id=i.pessoa_observacao_id
        WHERE i.linkage_run_id=r.linkage_run_id) AS origins
    FROM identidade.linkage_run r WHERE r.tipo_run='FULL' AND r.modelo_versao=9
    AND r.solicitado_por=N'V9_DEV_E2E_FULL_DIAGNOSTIC' FOR JSON PATH)),N'[]');
