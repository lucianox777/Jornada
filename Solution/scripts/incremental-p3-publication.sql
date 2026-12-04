-- Executado dentro do mesmo snapshot privado que #current, depois da publicação.
-- Somente as contagens de divergências saem deste lote.
WITH actual AS (
    SELECT pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status,COUNT_BIG(*) AS quantidade
    FROM identidade.v_vinculo_corrente
    GROUP BY pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status
), oracle AS (
    SELECT pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status,COUNT_BIG(*) AS quantidade
    FROM #current GROUP BY pessoa_observacao_id,pessoa_uuid,metodo_resolucao,status
), extra AS (SELECT * FROM actual EXCEPT SELECT * FROM oracle),
missing AS (SELECT * FROM oracle EXCEPT SELECT * FROM actual),
precedence AS (
    SELECT c.pessoa_origem_id,c.pessoa_observacao_id,ROW_NUMBER() OVER(
        PARTITION BY c.pessoa_origem_id ORDER BY c.data_referencia DESC,c.recebido_em DESC,q.ordinal DESC) pos
    FROM silver.pessoa_confirmacao_cadastral c
    JOIN ingestao.lote l ON l.lote_id=c.lote_id
    JOIN ingestao.v9_fila_entrega q ON q.entrega_id=l.entrega_id AND q.estado_terminal IS NULL
), temporal AS (
    SELECT i.item_processado_id FROM ingestao.item_processado i
    JOIN ingestao.lote l ON l.lote_id=i.lote_id JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
    LEFT JOIN silver.pessoa_confirmacao_cadastral c ON c.item_processado_id=i.item_processado_id
    LEFT JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=c.pessoa_observacao_id
    LEFT JOIN ingestao.v9_fila_entrega q ON q.entrega_id=e.entrega_id AND q.estado_terminal IS NULL
    WHERE i.classe_item=N'PESSOA' AND (
        c.confirmacao_id IS NULL OR o.pessoa_observacao_id IS NULL OR q.ordinal IS NULL OR
        c.ordinal_admissao IS NULL OR c.ordinal_admissao<>q.ordinal OR c.recebido_em<>q.recebido_em OR
        c.lote_id<>i.lote_id OR c.pessoa_origem_id<>i.pessoa_origem_id OR c.pessoa_origem_id<>o.pessoa_origem_id OR
        i.data_referencia_cadastral IS NULL OR c.data_referencia<>e.data_referencia OR c.data_referencia<>i.data_referencia_cadastral OR
        c.conteudo_hash<>i.conteudo_hash COLLATE Latin1_General_100_BIN2 OR
        c.conteudo_hash<>o.conteudo_hash COLLATE Latin1_General_100_BIN2 OR
        (o.lote_id=c.lote_id AND o.id_pessoa_entrega=c.codigo_entrega AND o.source_as_of<>c.data_referencia))
), invalid_current AS (
    SELECT p.pessoa_origem_id FROM precedence p
    CROSS APPLY silver.fn_vigencia_pessoa_cadastral(p.pessoa_origem_id,NULL) v0
    WHERE p.pos=1 AND (v0.estado<>'VIGENTE' OR v0.pessoa_observacao_id IS NULL OR v0.pessoa_observacao_id<>p.pessoa_observacao_id)
)
SELECT (SELECT 'p3Proof' AS dataset,
    (SELECT COUNT_BIG(*) FROM extra)+(SELECT COUNT_BIG(*) FROM missing) AS publicationDifferences,
    (SELECT COUNT_BIG(*) FROM temporal) AS confirmationDifferences,
    (SELECT COUNT_BIG(*) FROM invalid_current) AS precedenceDifferences,
    (SELECT COUNT_BIG(*) FROM #current WHERE metodo_resolucao=N'PROPAGACAO_NA_ORIGEM') AS propagatedObservations,
    (SELECT COUNT_BIG(*) FROM precedence WHERE pos=1) AS originsWithConfirmation
    FOR JSON PATH,WITHOUT_ARRAY_WRAPPER);
