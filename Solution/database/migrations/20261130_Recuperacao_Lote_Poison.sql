-- Uma autorização registrada abre uma tentativa adicional no Processor normal.
IF OBJECT_ID(N'ingestao.lote_recuperacao', N'U') IS NULL
    CREATE TABLE ingestao.lote_recuperacao (
        lote_id UNIQUEIDENTIFIER NOT NULL,
        tentativa_count INT NOT NULL,
        entrega_id UNIQUEIDENTIFIER NOT NULL,
        payload_sha256 CHAR(64) NOT NULL,
        gestor_pessoa_versao_id BIGINT NOT NULL,
        tipo_registro_versao_id BIGINT NULL,
        erro_codigo NVARCHAR(80) NOT NULL,
        poison_em DATETIMEOFFSET(7) NOT NULL,
        referencia_correcao NVARCHAR(200) NOT NULL,
        principal_sql SYSNAME NOT NULL,
        autorizado_em DATETIMEOFFSET(7) NOT NULL,
        CONSTRAINT pk_lote_recuperacao PRIMARY KEY (lote_id,tentativa_count)
    );
GO
CREATE OR ALTER PROCEDURE ingestao.sp_autorizar_recuperacao_poison_dev
    @entrega_id UNIQUEIDENTIFIER, @lote_id UNIQUEIDENTIFIER, @tentativa_count INT,
    @sha_esperado VARCHAR(128), @referencia_correcao NVARCHAR(4000)
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF (COALESCE(IS_ROLEMEMBER('db_owner'),0) <> 1 AND COALESCE(IS_SRVROLEMEMBER('sysadmin'),0) <> 1)
       OR NOT EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0
                      AND name=N'Jornada.EnvironmentProfile' AND CONVERT(nvarchar(32),value)=N'Development')
        THROW 52991,'Recuperacao administrativa requer base DEV e operador autorizado.',1;
    IF @sha_esperado IS NULL OR DATALENGTH(@sha_esperado)<>64
       OR @sha_esperado COLLATE Latin1_General_100_BIN2 LIKE '%[^A-Fa-f0-9]%'
       OR @tentativa_count IS NULL OR @tentativa_count<1
       OR NULLIF(TRIM(@referencia_correcao),N'') IS NULL OR DATALENGTH(@referencia_correcao)>400
        THROW 52992,'Identificacao da tentativa ou referencia de correcao invalida.',1;

    DECLARE @transacao_propria BIT = CASE WHEN @@TRANCOUNT=0 THEN 1 ELSE 0 END;
    IF @transacao_propria=1 BEGIN TRANSACTION;
    ELSE SAVE TRANSACTION recuperacao_poison;
    BEGIN TRY
        DECLARE @agora DATETIMEOFFSET(7)=SYSUTCDATETIME();
        -- Serializar as autorizações de todos os lotes da entrega.
        IF NOT EXISTS (SELECT 1 FROM ingestao.entrega WITH (UPDLOCK,HOLDLOCK)
                       WHERE entrega_id=@entrega_id AND payload_sha256=@sha_esperado)
            THROW 52993,'Entrega ou bytes divergentes.',1;
        IF EXISTS (SELECT 1 FROM ingestao.lote_recuperacao
                   WHERE lote_id=@lote_id AND entrega_id=@entrega_id AND tentativa_count=@tentativa_count
                     AND payload_sha256=@sha_esperado AND referencia_correcao=@referencia_correcao)
        BEGIN
            IF @transacao_propria=1 COMMIT TRANSACTION;
            RETURN;
        END;
        IF EXISTS (SELECT 1 FROM ingestao.lote WITH (UPDLOCK,HOLDLOCK)
                   WHERE entrega_id=@entrega_id AND status IN ('REJEITADO','QUARENTENA'))
            THROW 52994,'Rejeicao de contrato ou quarentena de integridade.',1;
        INSERT ingestao.lote_recuperacao
            (lote_id,tentativa_count,entrega_id,payload_sha256,gestor_pessoa_versao_id,tipo_registro_versao_id,
             erro_codigo,poison_em,referencia_correcao,principal_sql,autorizado_em)
        SELECT l.lote_id,l.tentativa_count,e.entrega_id,e.payload_sha256,e.gestor_pessoa_versao_id,
               e.tipo_registro_versao_id,l.erro_codigo,l.poison_em,@referencia_correcao,ORIGINAL_LOGIN(),@agora
          FROM ingestao.lote l WITH (UPDLOCK,HOLDLOCK)
          JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
         WHERE l.lote_id=@lote_id AND l.entrega_id=@entrega_id AND l.tentativa_count=@tentativa_count
           AND e.status='QUARENTENA' AND l.status='POISON' AND l.poison_em IS NOT NULL AND l.lease_id IS NULL
           AND l.erro_codigo IN ('BRONZE_STORAGE_INDISPONIVEL','FALHA_PROCESSAMENTO','LEASE_EXPIRADO_MAX_TENTATIVAS')
           AND EXISTS (SELECT 1 FROM bronze.entrega_arquivo b WITH (UPDLOCK,HOLDLOCK)
                       WHERE b.entrega_id=e.entrega_id AND b.payload_sha256=e.payload_sha256
                         AND b.estado_armazenamento='DISPONIVEL' AND b.expurgo_iniciado_em IS NULL AND b.expurgado_em IS NULL);
        IF @@ROWCOUNT<>1 THROW 52995,'Lote nao elegivel para recuperacao.',1;
        UPDATE ingestao.lote SET status='PENDENTE',poison_em=NULL,proxima_tentativa_em=@agora,atualizado_em=@agora
         WHERE lote_id=@lote_id;
        EXEC ingestao.sp_recalcular_entrega @entrega_id=@entrega_id;
        IF @transacao_propria=1 COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @transacao_propria=1 AND XACT_STATE()<>0 ROLLBACK TRANSACTION;
        ELSE IF @transacao_propria=0 AND XACT_STATE()=1 ROLLBACK TRANSACTION recuperacao_poison;
        THROW;
    END CATCH;
END;
GO
