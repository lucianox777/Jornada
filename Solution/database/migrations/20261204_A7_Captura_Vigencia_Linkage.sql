-- Conservar os estados dos cortes históricos e identificar a nova regra de captura.
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID(N'identidade.linkage_run_vigencia_origem')
               AND name=N'ck_run_vigencia_estado_a7')
BEGIN
    ALTER TABLE identidade.linkage_run_vigencia_origem DROP CONSTRAINT ck_run_vigencia_estado;
    ALTER TABLE identidade.linkage_run_vigencia_origem WITH CHECK ADD CONSTRAINT ck_run_vigencia_estado_a7 CHECK
        (estado IN ('VIGENTE_NO_RUN','EMPATE_CONTRADITORIO','VIGENTE_FORA_DO_RUN','EVIDENCIA_INCOMPLETA','CONFIRMADA_A7'));
END;
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'ingestao.item_processado')
               AND name=N'ix_item_pessoa_origem_confirmacao')
    CREATE INDEX ix_item_pessoa_origem_confirmacao ON ingestao.item_processado(pessoa_origem_id,item_processado_id)
        INCLUDE(lote_id,codigo_origem,resultado,versao_interna,conteudo_hash,data_referencia,data_referencia_cadastral)
        WHERE classe_item=N'PESSOA' AND pessoa_origem_id IS NOT NULL;
GO
CREATE OR ALTER PROCEDURE identidade.sp_capturar_vigencia_cadastral_linkage
    @run uniqueidentifier,@replay_de uniqueidentifier=NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT=0 OR @replay_de IS NOT NULL OR NOT EXISTS (
        SELECT 1 FROM identidade.linkage_run WITH(UPDLOCK,HOLDLOCK)
        WHERE linkage_run_id=@run AND status='PREPARANDO' AND tipo_run<>'REPLAY')
        THROW 52987,'A7: captura exige preparacao transacional de um novo run.',1;
    IF EXISTS (SELECT 1 FROM identidade.linkage_run_vigencia_origem WITH(HOLDLOCK) WHERE linkage_run_id=@run)
        THROW 52988,'A7: corte ja capturado.',1;

    SELECT DISTINCT p.pessoa_origem_id INTO #origens
    FROM identidade.linkage_run_item i WITH(HOLDLOCK)
    JOIN silver.pessoa_observacao p WITH(HOLDLOCK) ON p.pessoa_observacao_id=i.pessoa_observacao_id
    WHERE i.linkage_run_id=@run AND p.pessoa_origem_id IS NOT NULL;
    CREATE UNIQUE CLUSTERED INDEX ix_origens ON #origens(pessoa_origem_id);

    -- O recibo A7 continua disponível depois da retenção do detalhe de ingestão.
    -- Enquanto o detalhe existir, ele precisa concordar com a confirmação durável.
    SELECT o.pessoa_origem_id,v.data_referencia,v.confirmacao_id,
        (SELECT COUNT_BIG(*) FROM silver.pessoa_confirmacao_cadastral c WHERE c.pessoa_origem_id=o.pessoa_origem_id) quantidade,
        CASE WHEN v.estado='VIGENTE'
            AND NOT EXISTS (
                SELECT 1 FROM silver.pessoa_confirmacao_cadastral c
                JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
                JOIN ingestao.lote l ON l.lote_id=c.lote_id JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                WHERE c.pessoa_origem_id=o.pessoa_origem_id AND
                    (p.pessoa_origem_id IS NULL OR p.pessoa_origem_id<>o.pessoa_origem_id OR p.conteudo_hash COLLATE Latin1_General_100_BIN2<>c.conteudo_hash
                     OR c.data_referencia>e.data_referencia OR l.status<>'PROCESSADO' OR e.status<>'PROCESSADA'
                     OR (p.lote_id=c.lote_id AND p.id_pessoa_entrega=c.codigo_entrega AND p.source_as_of<>c.data_referencia)))
            AND NOT EXISTS (
                SELECT 1 FROM silver.pessoa_observacao p
                WHERE p.pessoa_origem_id=o.pessoa_origem_id AND NOT EXISTS (
                    SELECT 1 FROM silver.pessoa_confirmacao_cadastral c
                    WHERE c.lote_id=p.lote_id AND c.codigo_entrega=p.id_pessoa_entrega
                      AND c.pessoa_observacao_id=p.pessoa_observacao_id AND c.data_referencia=p.source_as_of
                      AND c.conteudo_hash=p.conteudo_hash COLLATE Latin1_General_100_BIN2)
                  AND NOT EXISTS (SELECT 1 FROM silver.pessoa_vigencia_legado l
                    WHERE l.pessoa_origem_id=p.pessoa_origem_id AND p.source_as_of<=l.limite_anterior
                      AND l.limite_anterior<v.data_referencia))
            AND NOT EXISTS (
                SELECT 1 FROM ingestao.item_processado i
                JOIN ingestao.lote l ON l.lote_id=i.lote_id JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
                LEFT JOIN silver.pessoa_confirmacao_cadastral c ON c.item_processado_id=i.item_processado_id
                LEFT JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
                WHERE i.classe_item='PESSOA' AND i.pessoa_origem_id=o.pessoa_origem_id AND
                    (c.confirmacao_id IS NULL OR c.pessoa_origem_id<>i.pessoa_origem_id OR c.lote_id<>i.lote_id
                     OR c.codigo_entrega<>i.codigo_origem OR c.conteudo_hash<>i.conteudo_hash COLLATE Latin1_General_100_BIN2
                     OR i.data_referencia<>e.data_referencia OR p.versao_interna<>i.versao_interna OR c.data_referencia<>COALESCE(i.data_referencia_cadastral,i.data_referencia)
                     OR (i.resultado<>'RETRANSMITIDO' AND (p.lote_id<>i.lote_id OR p.id_pessoa_entrega<>i.codigo_origem))))
            THEN 'CONFIRMADA_A7' ELSE 'EVIDENCIA_INCOMPLETA' END AS estado
    INTO #corte FROM #origens o CROSS APPLY silver.fn_vigencia_pessoa_cadastral(o.pessoa_origem_id,NULL) v;

    INSERT identidade.linkage_run_vigencia_origem(linkage_run_id,pessoa_origem_id,estado,data_referencia_maxima,quantidade_confirmacoes,quantidade_versoes_maxima)
    SELECT @run,pessoa_origem_id,estado,data_referencia,quantidade,IIF(estado='CONFIRMADA_A7',1,0) FROM #corte;
    INSERT identidade.linkage_run_vigencia_versao(linkage_run_id,pessoa_origem_id,pessoa_observacao_id,conteudo_hash,item_confirmacao_id,ordem_confirmacao)
    SELECT @run,c.pessoa_origem_id,c.pessoa_observacao_id,c.conteudo_hash,c.item_processado_id,1
    FROM #corte v JOIN silver.pessoa_confirmacao_cadastral c ON c.confirmacao_id=v.confirmacao_id
    WHERE v.estado='CONFIRMADA_A7';
END;
GO
CREATE OR ALTER FUNCTION identidade.fn_vigencia_publicacao_linkage(@run uniqueidentifier)
RETURNS TABLE AS RETURN (
    SELECT v.pessoa_origem_id,
           CASE WHEN v.estado<>'CONFIRMADA_A7' THEN COALESCE(d.estado,v.estado)
                WHEN i.pessoa_observacao_id IS NULL THEN 'SEM_PROPOSTA_VIGENTE'
                ELSE 'VIGENTE_NO_RUN' END estado,
           CASE WHEN v.estado='CONFIRMADA_A7' THEN m.pessoa_observacao_id ELSE d.representante_observacao_id END representante_observacao_id
    FROM identidade.linkage_run_vigencia_origem v
    LEFT JOIN identidade.linkage_run_vigencia_versao m ON v.estado='CONFIRMADA_A7'
         AND m.linkage_run_id=v.linkage_run_id AND m.pessoa_origem_id=v.pessoa_origem_id
    LEFT JOIN identidade.linkage_run_item i ON i.linkage_run_id=v.linkage_run_id AND i.pessoa_observacao_id=m.pessoa_observacao_id
    LEFT JOIN identidade.linkage_run_decisao_origem d ON v.estado<>'CONFIRMADA_A7'
         AND d.linkage_run_id=v.linkage_run_id AND d.pessoa_origem_id=v.pessoa_origem_id
    WHERE v.linkage_run_id=@run
);
GO
