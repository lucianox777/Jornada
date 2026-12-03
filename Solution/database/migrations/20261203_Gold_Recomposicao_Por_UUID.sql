-- Recomposição escalar por pessoa; a view do universo inteiro continua canônica.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
GO
-- initial_uuid já é chave UNIQUE não filtrada da tabela. O DT-06 verifica
-- a coluna líder porque o nome da constraint varia entre instalações.
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'identidade.pessoa_origem_progressiva') AND name=N'IX_progressiva_canonical_referencia')
 CREATE INDEX IX_progressiva_canonical_referencia
 ON identidade.pessoa_origem_progressiva(canonical_uuid,pessoa_origem_id)
 WHERE estado='REFERENCIA' AND canonical_uuid IS NOT NULL;
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'identidade.linkage_resultado') AND name=N'IX_linkage_resultado_destino_publicado')
 CREATE INDEX IX_linkage_resultado_destino_publicado
 ON identidade.linkage_resultado(pessoa_uuid_publicado,pessoa_observacao_id)
 WHERE pessoa_uuid_publicado IS NOT NULL;
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'identidade.identity_map') AND name=N'IX_identity_map_cpf_vigente_por_pessoa')
 CREATE INDEX IX_identity_map_cpf_vigente_por_pessoa
 ON identidade.identity_map(pessoa_uuid,vigencia_inicio DESC,identity_map_id DESC)
 INCLUDE(identificador,vigencia_fim)
 WHERE tipo='CPF' AND estado='ATIVO' AND vigencia_fim IS NULL;
GO
CREATE OR ALTER FUNCTION identidade.fn_observacoes_resolvidas_por_uuid(@pessoa_uuid UNIQUEIDENTIFIER)
RETURNS TABLE
AS RETURN (
    -- O destino histórico serve apenas para encontrar observações candidatas.
    -- O TOP(1) usa TODOS os destinos e também abstenções e conflitos.
    WITH candidatas AS (
        SELECT pessoa_observacao_id FROM identidade.vinculo_fonte
        WHERE pessoa_uuid=@pessoa_uuid AND ativo=1
        UNION
        SELECT pessoa_observacao_id FROM identidade.linkage_resultado
             WITH (FORCESEEK (IX_linkage_resultado_destino_publicado (pessoa_uuid_publicado)))
        WHERE pessoa_uuid_publicado IS NOT NULL AND pessoa_uuid_publicado=@pessoa_uuid
    )
    SELECT c.pessoa_observacao_id FROM candidatas c
    OUTER APPLY (
        SELECT TOP(1) r.linkage_run_id,r.pessoa_uuid_publicado,r.status_publicacao
        FROM identidade.linkage_resultado r
             WITH (FORCESEEK (IX_identidade_linkage_resultado_corrente (pessoa_observacao_id)))
        JOIN identidade.linkage_run lr ON lr.linkage_run_id=r.linkage_run_id
        WHERE r.pessoa_observacao_id=c.pessoa_observacao_id AND lr.status=N'PUBLICADO'
          AND r.resultado_publicacao IS NOT NULL AND r.status_publicacao IS NOT NULL AND r.publicado_em IS NOT NULL
        ORDER BY lr.publicado_em DESC,lr.iniciado_em DESC,lr.linkage_run_id DESC
    ) corrente
    WHERE EXISTS (
        SELECT 1 FROM identidade.vinculo_fonte base
        WHERE base.pessoa_observacao_id=c.pessoa_observacao_id AND base.ativo=1
          AND base.pessoa_uuid=@pessoa_uuid AND base.status=N'RESOLVIDO'
          AND (corrente.linkage_run_id IS NULL OR base.metodo_resolucao IN
                (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'))
    ) OR (
        corrente.pessoa_uuid_publicado=@pessoa_uuid AND corrente.status_publicacao=N'RESOLVIDO'
        AND NOT EXISTS (
            SELECT 1 FROM identidade.vinculo_fonte base
            WHERE base.pessoa_observacao_id=c.pessoa_observacao_id AND base.ativo=1
              AND base.metodo_resolucao IN
                (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')
        )
    )
);
GO
CREATE OR ALTER PROCEDURE identidade.sp_recompor_gold_pessoa @pessoa_uuid UNIQUEIDENTIFIER
AS
BEGIN
 SET NOCOUNT ON;
 SET XACT_ABORT ON;
 DECLARE @jornada_own_tran BIT=CASE WHEN @@TRANCOUNT=0 THEN 1 ELSE 0 END;
 IF @jornada_own_tran=1 BEGIN TRANSACTION;
 BEGIN TRY
   IF NOT EXISTS(SELECT 1 FROM identidade.pessoa WHERE pessoa_uuid=@pessoa_uuid AND status='ATIVO')
   BEGIN
     DELETE FROM gold.pessoa WHERE pessoa_uuid=@pessoa_uuid;
     IF @jornada_own_tran=1 COMMIT TRANSACTION;
     RETURN;
   END;

   DECLARE @src TABLE(
     pessoa_uuid UNIQUEIDENTIFIER NOT NULL PRIMARY KEY,
     cpf CHAR(11) NULL,
     nome_completo NVARCHAR(500) NULL,
     data_nascimento DATE NULL,
     nome_mae NVARCHAR(500) NULL,
     fontes INT NOT NULL,
     divergente BIT NOT NULL,
     cpf_ausente_motivo NVARCHAR(50) NULL,
     estado_identidade NVARCHAR(20) NOT NULL,
     completude_nucleo NVARCHAR(20) NOT NULL
   );

   ;WITH obs_ids AS(
      SELECT pessoa_observacao_id
      FROM identidade.fn_observacoes_resolvidas_por_uuid(@pessoa_uuid)

      UNION

      -- referência progressiva já publicada
      SELECT po.pessoa_observacao_id
      FROM silver.pessoa_observacao po
      JOIN identidade.pessoa_origem_progressiva p
        ON p.pessoa_origem_id=po.pessoa_origem_id
      WHERE p.estado='REFERENCIA' AND p.canonical_uuid=@pessoa_uuid

      UNION

      -- casca progressiva própria; initial_uuid é linhagem, não evidência
      SELECT po.pessoa_observacao_id
      FROM silver.pessoa_observacao po
      JOIN identidade.pessoa_origem_progressiva p
        ON p.pessoa_origem_id=po.pessoa_origem_id
      WHERE p.initial_uuid=@pessoa_uuid
        AND p.estado IN('PROVISORIA','INDEFINIDA')
   ),
   obs AS(
      SELECT po.*
      FROM silver.pessoa_observacao po
      JOIN obs_ids i ON i.pessoa_observacao_id=po.pessoa_observacao_id
   ),
   stats AS(
      SELECT COUNT(DISTINCT gestor_id) fontes,
             CASE
               WHEN COUNT(DISTINCT nome_cmp)>1
                 OR COUNT(DISTINCT CONVERT(char(10),data_nascimento,23))>1
                 OR COUNT(DISTINCT nome_mae_cmp)>1
               THEN CAST(1 AS bit)
               ELSE CAST(0 AS bit)
             END divergente
      FROM obs
   )
   INSERT @src(
     pessoa_uuid,cpf,nome_completo,data_nascimento,nome_mae,fontes,divergente,
     cpf_ausente_motivo,estado_identidade,completude_nucleo)
   SELECT @pessoa_uuid,
          COALESCE(
            (SELECT TOP(1) identificador
             FROM identidade.identity_map
             WHERE pessoa_uuid=@pessoa_uuid
               AND tipo='CPF'
               AND vigencia_fim IS NULL
               AND estado='ATIVO'
             ORDER BY vigencia_inicio DESC,identity_map_id DESC),
            cpf_src.cpf),
          nome_src.nome_completo,
          nasc_src.data_nascimento,
          mae_src.nome_mae,
          st.fontes,
          st.divergente,
          cpf_ausencia.cpf_ausente_motivo,
          CASE
            WHEN EXISTS(
              SELECT 1
              FROM identidade.fn_observacoes_resolvidas_por_uuid(@pessoa_uuid))
              OR EXISTS(
                SELECT 1
                FROM identidade.pessoa_origem_progressiva p
                WHERE p.estado='REFERENCIA' AND p.canonical_uuid=@pessoa_uuid)
              OR EXISTS(
                SELECT 1
                FROM identidade.cpf_ancora a
                WHERE a.pessoa_uuid=@pessoa_uuid)
              THEN 'REFERENCIA'
            WHEN EXISTS(
              SELECT 1
              FROM identidade.pessoa_origem_progressiva p
              WHERE p.initial_uuid=@pessoa_uuid AND p.estado='INDEFINIDA')
              THEN 'INDEFINIDA'
            ELSE 'PROVISORIA'
          END,
          CASE
            WHEN nome_src.nome_completo IS NOT NULL
             AND nasc_src.data_nascimento IS NOT NULL
             AND mae_src.nome_mae IS NOT NULL
              THEN 'COMPLETO'
            ELSE 'PARCIAL'
          END
   FROM stats st
   OUTER APPLY(
      SELECT TOP(1) o.cpf
      FROM obs o
      LEFT JOIN silver.pessoa_campo_verificacao_observacao v
        ON v.pessoa_observacao_id=o.pessoa_observacao_id
       AND v.campo_codigo='CPF'
      WHERE o.cpf IS NOT NULL
      ORDER BY CASE WHEN v.pessoa_campo_verificacao_id IS NULL THEN 1 ELSE 0 END,
               v.verificado_em DESC,o.source_as_of DESC,o.pessoa_observacao_id DESC
   ) cpf_src
   OUTER APPLY(
      SELECT TOP(1) o.cpf_ausente_motivo
      FROM obs o
      WHERE o.cpf IS NULL
        AND o.cpf_ausente_motivo IS NOT NULL
      ORDER BY o.source_as_of DESC,o.pessoa_observacao_id DESC
   ) cpf_ausencia
   OUTER APPLY(
      SELECT TOP(1) o.nome_completo
      FROM obs o
      LEFT JOIN silver.pessoa_campo_verificacao_observacao v
        ON v.pessoa_observacao_id=o.pessoa_observacao_id
       AND v.campo_codigo='NOME_COMPLETO'
      WHERE o.nome_completo IS NOT NULL
      ORDER BY CASE WHEN v.pessoa_campo_verificacao_id IS NULL THEN 1 ELSE 0 END,
               v.verificado_em DESC,o.source_as_of DESC,o.pessoa_observacao_id DESC
   ) nome_src
   OUTER APPLY(
      SELECT TOP(1) o.data_nascimento
      FROM obs o
      LEFT JOIN silver.pessoa_campo_verificacao_observacao v
        ON v.pessoa_observacao_id=o.pessoa_observacao_id
       AND v.campo_codigo='DATA_NASCIMENTO'
      WHERE o.data_nascimento IS NOT NULL
      ORDER BY CASE WHEN v.pessoa_campo_verificacao_id IS NULL THEN 1 ELSE 0 END,
               v.verificado_em DESC,o.source_as_of DESC,o.pessoa_observacao_id DESC
   ) nasc_src
   OUTER APPLY(
      SELECT TOP(1) o.nome_mae
      FROM obs o
      LEFT JOIN silver.pessoa_campo_verificacao_observacao v
        ON v.pessoa_observacao_id=o.pessoa_observacao_id
       AND v.campo_codigo='NOME_MAE'
      WHERE o.nome_mae IS NOT NULL
      ORDER BY CASE WHEN v.pessoa_campo_verificacao_id IS NULL THEN 1 ELSE 0 END,
               v.verificado_em DESC,o.source_as_of DESC,o.pessoa_observacao_id DESC
   ) mae_src
   WHERE EXISTS(SELECT 1 FROM obs);

   MERGE gold.pessoa WITH (HOLDLOCK) AS t
   USING @src s ON t.pessoa_uuid=s.pessoa_uuid
   WHEN MATCHED THEN UPDATE SET
        cpf=s.cpf,
        status_cpf=CASE
          WHEN s.cpf IS NOT NULL THEN N'PRESENTE'
          ELSE COALESCE(s.cpf_ausente_motivo,N'SEM_CPF')
        END,
        nome_completo=s.nome_completo,
        data_nascimento=s.data_nascimento,
        nome_mae=s.nome_mae,
        fontes_distintas=s.fontes,
        estado_concordancia=CASE
          WHEN s.divergente=1 THEN 'DIVERGENTE'
          WHEN s.fontes>1 THEN 'CORROBORADO'
          ELSE 'BASELINE_FONTE_UNICA'
        END,
        estado_identidade=s.estado_identidade,
        completude_nucleo=s.completude_nucleo,
        atualizado_em=SYSDATETIMEOFFSET()
   WHEN NOT MATCHED THEN INSERT(
        pessoa_uuid,cpf,status_cpf,nome_completo,data_nascimento,nome_mae,
        fontes_distintas,estado_concordancia,estado_identidade,completude_nucleo,atualizado_em)
        VALUES(
          s.pessoa_uuid,s.cpf,
          CASE
          WHEN s.cpf IS NOT NULL THEN N'PRESENTE'
          ELSE COALESCE(s.cpf_ausente_motivo,N'SEM_CPF')
        END,
          s.nome_completo,s.data_nascimento,s.nome_mae,s.fontes,
          CASE
            WHEN s.divergente=1 THEN 'DIVERGENTE'
            WHEN s.fontes>1 THEN 'CORROBORADO'
            ELSE 'BASELINE_FONTE_UNICA'
          END,
          s.estado_identidade,s.completude_nucleo,SYSDATETIMEOFFSET());

   -- initial_uuid associado a outra referência deixa a Gold corrente,
   -- mas permanece imutável no ledger/eventos.
   IF NOT EXISTS(SELECT 1 FROM @src)
     DELETE FROM gold.pessoa WHERE pessoa_uuid=@pessoa_uuid;

   IF @jornada_own_tran=1 COMMIT TRANSACTION;
 END TRY
 BEGIN CATCH
   IF @jornada_own_tran=1 AND XACT_STATE()<>0 ROLLBACK TRANSACTION;
   THROW;
 END CATCH
END;
GO
