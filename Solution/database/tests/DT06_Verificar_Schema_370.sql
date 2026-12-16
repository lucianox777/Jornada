-- DT-06: verificador SQL read-only após baseline ou upgrade (sem reset).
SET NOCOUNT ON;
IF OBJECT_ID(N'jornada.schema_migration',N'U') IS NULL
    THROW 51366, 'DT06: ledger ausente.', 1;
IF (SELECT COUNT(*) FROM jornada.schema_migration) <> 93
    THROW 51367, 'DT06: conjunto de migrations incompleto ou inesperado.', 1;
IF (SELECT COUNT(*) FROM jornada.schema_migration WHERE migration_name IN (
        N'migrations/20261129_DT10_Vigencia_Cadastral.sql',
        N'migrations/20261129_DT10_Publicacao_Vigencia_Cadastral.sql')) <> 2
    THROW 51367, 'DT06: migrations de vigencia DT-10 ausentes.', 1;
IF NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261130_D8_Reenvio_Entrega.sql')
    OR OBJECT_ID(N'ingestao.entrega_chave_reenvio', N'U') IS NULL
    OR NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'ingestao.entrega') AND name=N'IX_entrega_gestor_sha_recebido')
    THROW 51367, 'DT06: estrutura de reenvio da Entrega D8 ausente.', 1;
IF OBJECT_ID(N'ingestao.sp_autorizar_recuperacao_poison_dev',N'P') IS NULL
    OR OBJECT_ID(N'ingestao.lote_recuperacao',N'U') IS NULL
    THROW 51367, 'DT06: recuperação governada ausente.', 1;
IF NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261203_Gold_Recomposicao_Por_UUID.sql')
   OR OBJECT_ID(N'identidade.fn_observacoes_resolvidas_por_uuid',N'IF') IS NULL
   OR NOT EXISTS (SELECT 1 FROM sys.sql_expression_dependencies WHERE referencing_id=OBJECT_ID(N'identidade.sp_recompor_gold_pessoa')
                   AND referenced_id=OBJECT_ID(N'identidade.fn_observacoes_resolvidas_por_uuid'))
   OR EXISTS (
       SELECT 1 FROM (VALUES
         (N'identidade.pessoa_origem_progressiva',N'canonical_uuid',N'IX_progressiva_canonical_referencia'),
         (N'identidade.linkage_resultado',N'pessoa_uuid_publicado',N'IX_linkage_resultado_destino_publicado'),
         (N'identidade.identity_map',N'pessoa_uuid',N'IX_identity_map_cpf_vigente_por_pessoa'),
         (N'identidade.linkage_resultado',N'pessoa_observacao_id',N'IX_identidade_linkage_resultado_corrente'),
         (N'identidade.pessoa_origem_progressiva',N'initial_uuid',NULL)
       ) esperado(objeto,coluna,nome)
       WHERE NOT EXISTS (
         SELECT 1 FROM sys.indexes i JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id
         WHERE i.object_id=OBJECT_ID(esperado.objeto) AND i.is_disabled=0 AND i.is_hypothetical=0 AND ic.key_ordinal=1
           AND COL_NAME(ic.object_id,ic.column_id)=esperado.coluna
           AND (i.name=esperado.nome OR (esperado.nome IS NULL AND i.is_unique=1 AND i.has_filter=0))))
    THROW 51367, 'DT06: recomposicao Gold por UUID ou indice de acesso ausente.', 1;
IF EXISTS(SELECT 1 FROM jornada.schema_migration WHERE LEN(sha256)<>64 OR sha256 LIKE '%[^0-9a-f]%')
    THROW 51368, 'DT06: checksum inválido.', 1;
IF COALESCE(CONVERT(nvarchar(32),(SELECT value FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.SolutionSchema')),N'') <> N'3.70'
    THROW 51369, 'DT06: schema esperado 3.70 não confirmado.', 1;
IF OBJECT_ID(N'gold.pessoa',N'U') IS NULL OR OBJECT_ID(N'identidade.identity_map',N'U') IS NULL OR OBJECT_ID(N'bronze.entrega_arquivo',N'U') IS NULL
    THROW 51370, 'DT06: objetos estruturais obrigatórios ausentes.', 1;
-- A successful ledger count
-- alone must not certify an installation missing the governed SQL contract.
IF OBJECT_ID(N'identidade.v9_dt10_lower_policy',N'U') IS NULL
   OR OBJECT_ID(N'auditoria.v9_dt10_lower_policy_autorizacao',N'U') IS NULL
   OR OBJECT_ID(N'auditoria.tr_v9_dt10_lower_policy_autorizacao_append_only',N'TR') IS NULL
   OR OBJECT_ID(N'auditoria.sp_autorizar_v9_dt10_lower_policy',N'P') IS NULL
   OR OBJECT_ID(N'identidade.sp_publicar_resolucao_progressiva_linkage_lote',N'P') IS NULL
    THROW 51371, 'DT06: contrato DT-10 V9 ausente.', 1;
IF COL_LENGTH(N'identidade.v9_dt10_lower_policy',N'habilitada') IS NULL
   OR COL_LENGTH(N'identidade.v9_dt10_lower_policy',N'limiar_inferior') IS NULL
   OR COL_LENGTH(N'identidade.v9_dt10_lower_policy',N'limiar_superior') IS NULL
   OR COL_LENGTH(N'identidade.v9_dt10_lower_policy',N'fit_fingerprint') IS NULL
   OR COL_LENGTH(N'identidade.v9_dt10_lower_policy',N'snapshot_sha256') IS NULL
   OR COL_LENGTH(N'auditoria.v9_dt10_lower_policy_autorizacao',N'politica_sha256') IS NULL
    THROW 51372, 'DT06: colunas criticas DT-10 V9 ausentes.', 1;
IF NOT EXISTS(
    SELECT 1 FROM sys.default_constraints dc
    JOIN sys.columns c ON c.object_id=dc.parent_object_id
                      AND c.column_id=dc.parent_column_id
    WHERE dc.parent_object_id=OBJECT_ID(N'identidade.v9_dt10_lower_policy',N'U')
      AND c.name=N'habilitada'
      AND REPLACE(REPLACE(REPLACE(dc.definition,N'(',N''),N')',N''),N' ',N'')=N'0')
    THROW 51373, 'DT06: DT-10 V9 sem default OFF verificavel.', 1;
IF NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261203_V9_Incremental_Corte_SQL.sql')
   OR NOT EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.IncrementalPublication' AND CONVERT(nvarchar(60),value)=N'20261203')
   OR OBJECT_ID(N'identidade.sp_publicar_resolucao_progressiva_linkage_lote',N'P') IS NULL
   OR OBJECT_ID(N'gold.vw_referencia_documental_por_atributo',N'V') IS NULL
   OR NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261204_Gold_Precedencia_Documental.sql')
   OR NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261204_V9_Gold_Nome_Publicacao_Por_UUID.sql')
   OR NOT EXISTS (SELECT 1 FROM sys.sql_expression_dependencies WHERE referencing_id=OBJECT_ID(N'gold.tr_pessoa_nome_publicacao')
                  AND referenced_id=OBJECT_ID(N'identidade.fn_observacoes_resolvidas_por_uuid'))
    THROW 51370,'DT06: publicacao incremental canonica ausente.',1;

IF NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261202_A7_Confirmacao_Cadastral.sql')
   OR NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261204_A7_Captura_Vigencia_Linkage.sql')
   OR OBJECT_ID(N'silver.pessoa_confirmacao_cadastral',N'U') IS NULL OR OBJECT_ID(N'silver.pessoa_vigencia_legado',N'U') IS NULL
   OR OBJECT_ID(N'silver.fn_vigencia_pessoa_cadastral',N'IF') IS NULL
   OR COL_LENGTH(N'ingestao.item_processado',N'data_referencia_cadastral') IS NULL
   OR COL_LENGTH(N'silver.pessoa_confirmacao_cadastral',N'item_processado_id') IS NULL
   OR EXISTS(SELECT 1 FROM (VALUES(N'silver.tr_confirmacao_cadastral_imutavel'),
                                  (N'silver.tr_observacao_source_as_of_imutavel'),
                                  (N'identidade.tr_progressiva_projetar_fatos_historicos')) exigida(nome)
             WHERE NOT EXISTS(SELECT 1 FROM sys.triggers WHERE object_id=OBJECT_ID(exigida.nome,N'TR') AND is_disabled=0))
   OR NOT EXISTS(SELECT 1 FROM sys.sql_expression_dependencies
                 WHERE referencing_id=OBJECT_ID(N'identidade.sp_capturar_vigencia_cadastral_linkage')
                 AND referenced_id=OBJECT_ID(N'silver.fn_vigencia_pessoa_cadastral'))
    THROW 51379,'DT06: confirmacao cadastral duravel A7 ausente.',1;

IF OBJECT_ID(N'identidade.sp_conferir_vinculo_vigente',N'P') IS NULL
   OR NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261206_Vinculo_Vigente_Por_Observacao.sql')
   OR NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261206_Vinculo_Vigente_Recalculo_Dirigido.sql')
   OR EXISTS (SELECT 1 FROM (VALUES
        (N'identidade.tr_vigente_vinculo_fonte'),
        (N'identidade.tr_vigente_linkage_resultado'),
        (N'silver.tr_vigente_pessoa_observacao'),
        (N'identidade.tr_vigente_pessoa_origem_progressiva'),
        (N'identidade.tr_vigente_pessoa_origem_progressiva_evento'),
        (N'identidade.tr_vigente_linkage_run')) exigida(nome)
       WHERE NOT EXISTS(SELECT 1 FROM sys.triggers WHERE object_id=OBJECT_ID(exigida.nome,N'TR') AND is_disabled=0))
    THROW 51379,'DT06: manutencao do vinculo vigente incompleta.',1;

IF NOT EXISTS (SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261206_Cpf_Vigente_Na_Origem.sql')
   OR OBJECT_ID(N'identidade.reancoragem_cpf_origem',N'U') IS NULL
   OR OBJECT_ID(N'identidade.reavaliacao_origem_apos_cpf',N'U') IS NULL
   OR OBJECT_ID(N'identidade.reavaliacao_cpf_run',N'U') IS NULL
   OR OBJECT_ID(N'identidade.sp_aplicar_cpf_vigente_origem',N'P') IS NULL
   OR OBJECT_ID(N'identidade.sp_capturar_reavaliacao_cpf',N'P') IS NULL
   OR OBJECT_ID(N'identidade.v_desfecho_reavaliacao_cpf',N'V') IS NULL
   OR OBJECT_ID(N'identidade.sp_publicar_reavaliacao_cpf',N'P') IS NULL
   OR OBJECT_ID(N'identidade.sp_incluir_referencias_anteriores_cpf',N'P') IS NULL
   OR OBJECT_ID(N'identidade.sp_verificar_reancoragem_cpf',N'P') IS NULL
   OR EXISTS(SELECT 1 FROM (VALUES(N'identidade.tr_reancoragem_cpf_origem_imutavel'),
        (N'identidade.tr_reavaliacao_origem_apos_cpf_imutavel'),(N'identidade.tr_reavaliacao_cpf_run_imutavel')) exigida(nome)
        WHERE NOT EXISTS(SELECT 1 FROM sys.triggers WHERE object_id=OBJECT_ID(exigida.nome,N'TR') AND is_disabled=0))
    THROW 51379,'DT06: reancoragem ou reavaliacao por CPF incompleta.',1;

-- Existence alone is insufficient: a disabled append-only trigger would leave
-- the DT-15 attestation mutable while a schema-only preflight still passed.
IF EXISTS(
    SELECT 1 FROM sys.triggers t
    WHERE t.object_id=OBJECT_ID(N'auditoria.tr_v9_dt10_lower_policy_autorizacao_append_only',N'TR')
      AND t.is_disabled=1)
    THROW 51374, 'DT06: trigger append-only DT-15 desabilitada.', 1;
SELECT N'DT06_VERIFY_OK' AS resultado, (SELECT COUNT(*) FROM jornada.schema_migration) AS migrations;
GO

-- #2097 installs a disabled DEV counterpart; it never replaces the ordinary publisher.
IF NOT EXISTS(SELECT 1 FROM jornada.schema_migration WHERE migration_name=N'migrations/20261214_V9_Estoque_Indefinida_2097.sql')
 OR OBJECT_ID(N'runner_dev.stock2097_model',N'U') IS NULL
 OR OBJECT_ID(N'runner_dev.register_stock2097_model',N'P') IS NULL
 OR OBJECT_ID(N'runner_dev.issue_stock2097_grant',N'P') IS NULL
 OR OBJECT_ID(N'runner_dev.validate_stock2097_proposals',N'P') IS NULL
 OR OBJECT_ID(N'runner_dev.publish_stock2097',N'P') IS NULL
 THROW 51367,'DT06: contrato DEV experimental 2097 ausente.',1;
