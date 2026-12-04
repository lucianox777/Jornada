-- Instalar pelo administrador na base descartável já provisionada, antes do primeiro pacote.
:on error exit
DECLARE @attempt uniqueidentifier=(
    SELECT TRY_CONVERT(uniqueidentifier,CONVERT(nvarchar(36),value))
    FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.V9.DevAttempt');
IF @attempt IS NULL OR @attempt='00000000-0000-0000-0000-000000000000'
    OR DB_NAME() COLLATE Latin1_General_100_BIN2<>N'JornadaV9Dev_'+REPLACE(LOWER(CONVERT(nvarchar(36),@attempt)),N'-',N'')
    OR NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.EnvironmentProfile'
                  AND CONVERT(nvarchar(80),value) COLLATE Latin1_General_100_BIN2=N'Development')
    THROW 52993,'Incremental publication requires an identified disposable DEV database.',1;
GO
:r database/migrations/20261125_Linkage_Publication_Scale.sql
:r database/migrations/20261126_Linkage_Publication_Scale_V2.sql
:r database/migrations/20261126_Linkage_Publication_Scale_V3.sql
:r database/migrations/20261204_V9_Gold_Nome_Publicacao_Por_UUID.sql
IF NOT EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.IncrementalPublication'
               AND CONVERT(nvarchar(60),value)=N'20261203')
    THROW 52993,'Missing canonical incremental publication migration.',1;
GO
