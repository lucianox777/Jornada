// Synthetic package inputs for the disposable b1/r1/T3 SQL fixture.
namespace Jornada.Tests.Unit;

internal static class V9PersonPackageFixture
{
    internal const string Create = """
        CREATE TABLE #v9_package_person(
          seq int IDENTITY PRIMARY KEY, gestor_id bigint NOT NULL, codigo_pessoa_origem nvarchar(120) NOT NULL,
          versao_interna int NOT NULL, conteudo_hash char(64) NOT NULL, cpf char(11), cpf_ausente_motivo nvarchar(40),
          nome_completo nvarchar(400), nome_cmp nvarchar(400), data_nascimento date,
          nome_mae nvarchar(400), nome_mae_cmp nvarchar(400), source_as_of datetimeoffset(7) NOT NULL,
          emitted bit NOT NULL DEFAULT 0, UNIQUE(gestor_id,codigo_pessoa_origem,versao_interna)
        );
        """;

    // Emit only new packages authored in this connection, in fixture delivery order.
    // Both the Silver and item rows derive from the package input before the run.
    internal const string Emit = """
        SET XACT_ABORT ON;
        BEGIN TRANSACTION;
        DECLARE @pkgSequence int, @pkgManager bigint, @pkgSystem bigint, @pkgBase bigint, @pkgSchemaVersion bigint, @pkgCode nvarchar(120),
                @pkgVersion int, @pkgOrigin bigint, @pkgReference datetimeoffset(7), @pkgHash char(64),
                @pkgDelivery uniqueidentifier, @pkgLot uniqueidentifier;
        DECLARE @pkgShell TABLE(initial_uuid uniqueidentifier,legacy_uuid uniqueidentifier,estado nvarchar(40),versao bigint);
        WHILE EXISTS(SELECT 1 FROM #v9_package_person WHERE emitted=0)
        BEGIN
          SELECT TOP(1) @pkgSequence=seq,@pkgManager=gestor_id,@pkgCode=codigo_pessoa_origem,@pkgVersion=versao_interna,
                 @pkgReference=source_as_of,@pkgHash=conteudo_hash
            FROM #v9_package_person WHERE emitted=0 ORDER BY seq;
          SELECT @pkgSystem=s.sistema_origem_id,@pkgBase=b.base_pessoa_origem_id,@pkgSchemaVersion=p.gestor_pessoa_versao_id
            FROM ref.sistema_origem s JOIN ref.sistema_origem_base_pessoa b ON b.sistema_origem_id=s.sistema_origem_id AND b.padrao=1
            JOIN ref.gestor_pessoa_versao p ON p.gestor_id=s.gestor_id AND p.versao=7
            WHERE s.gestor_id=@pkgManager;
          IF @@ROWCOUNT<>1 THROW 52994,'Ambiguous synthetic package context.',1;
          SET @pkgOrigin=(SELECT pessoa_origem_id FROM silver.pessoa_origem
                        WHERE base_pessoa_origem_id=@pkgBase AND codigo_pessoa_origem=@pkgCode);
          IF @pkgVersion=1
          BEGIN
            IF @pkgOrigin IS NOT NULL THROW 52994,'Synthetic first version already exists.',1;
            INSERT silver.pessoa_origem(sistema_origem_id,base_pessoa_origem_id,codigo_pessoa_origem)
              VALUES(@pkgSystem,@pkgBase,@pkgCode);
            SET @pkgOrigin=SCOPE_IDENTITY();
          END
          ELSE IF @pkgOrigin IS NULL OR NOT EXISTS(SELECT 1 FROM #v9_package_person
                     WHERE gestor_id=@pkgManager AND codigo_pessoa_origem=@pkgCode AND versao_interna=@pkgVersion-1 AND emitted=1)
            THROW 52994,'Synthetic predecessor was not delivered in this fixture.',1;

          SET @pkgDelivery=NEWID();
          SET @pkgLot=NEWID();
          DECLARE @pkgPayload nvarchar(max)=(SELECT codigo_pessoa_origem,versao_interna,conteudo_hash,
              cpf,nome_completo,data_nascimento,nome_mae,source_as_of FROM #v9_package_person
              WHERE seq=@pkgSequence FOR JSON PATH,WITHOUT_ARRAY_WRAPPER,INCLUDE_NULL_VALUES);
          INSERT ingestao.entrega(entrega_id,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,
              idempotency_key,payload_sha256,bytes_recebidos,status,data_referencia,recebido_em)
            VALUES(@pkgDelivery,@pkgManager,@pkgSystem,@pkgSchemaVersion,CONCAT(@pkgCode,N'-',@pkgVersion),
              LOWER(CONVERT(char(64),HASHBYTES('SHA2_256',@pkgPayload),2)),DATALENGTH(@pkgPayload),'PROCESSADA',@pkgReference,SYSDATETIMEOFFSET());
          INSERT ingestao.lote(lote_id,entrega_id,lote_seq,lote_total,status,qtd_pessoas,qtd_registros)
            VALUES(@pkgLot,@pkgDelivery,1,1,'PROCESSADO',1,0);
          INSERT silver.pessoa_observacao(pessoa_origem_id,lote_id,gestor_id,codigo_pessoa_origem,id_pessoa_entrega,
              versao_interna,conteudo_hash,cpf,cpf_ausente_motivo,nome_completo,nome_cmp,data_nascimento,nome_mae,nome_mae_cmp,source_as_of)
            SELECT @pkgOrigin,@pkgLot,@pkgManager,@pkgCode,@pkgCode,@pkgVersion,@pkgHash,cpf,cpf_ausente_motivo,nome_completo,nome_cmp,
                   data_nascimento,nome_mae,nome_mae_cmp,@pkgReference FROM #v9_package_person WHERE seq=@pkgSequence;
          DECLARE @pkgObservation bigint=CONVERT(bigint,SCOPE_IDENTITY());
          INSERT ingestao.item_processado(lote_id,classe_item,pessoa_origem_id,codigo_origem,resultado,versao_interna,conteudo_hash,data_referencia,data_referencia_cadastral)
            VALUES(@pkgLot,'PESSOA',@pkgOrigin,@pkgCode,IIF(@pkgVersion=1,'INCLUIDO','VERSIONADO'),@pkgVersion,@pkgHash,@pkgReference,@pkgReference);
          DECLARE @pkgItem bigint=CONVERT(bigint,SCOPE_IDENTITY());
          INSERT silver.pessoa_confirmacao_cadastral(item_processado_id,pessoa_origem_id,pessoa_observacao_id,
              lote_id,codigo_entrega,conteudo_hash,data_referencia,recebido_em,ordinal_admissao)
            SELECT @pkgItem,@pkgOrigin,@pkgObservation,@pkgLot,@pkgCode,@pkgHash,@pkgReference,recebido_em,ordinal_admissao
            FROM ingestao.v_admissao_cadastral WHERE entrega_id=@pkgDelivery;
          IF @@ROWCOUNT<>1 THROW 52994,'Synthetic package admission missing.',1;
          IF @pkgVersion=1 INSERT @pkgShell EXEC identidade.sp_assegurar_origem_progressiva @pessoa_origem_id=@pkgOrigin;
          UPDATE #v9_package_person SET emitted=1 WHERE seq=@pkgSequence;
        END;
        COMMIT;
        """;
}
