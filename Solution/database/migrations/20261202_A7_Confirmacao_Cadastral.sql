-- A7. A confirmação sobrevive à retenção dos recibos detalhados de ingestão.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF OBJECT_ID('silver.pessoa_confirmacao_cadastral','U') IS NULL
BEGIN
    CREATE TABLE silver.pessoa_confirmacao_cadastral(
        confirmacao_id bigint IDENTITY PRIMARY KEY,
        pessoa_origem_id bigint NOT NULL REFERENCES silver.pessoa_origem,
        pessoa_observacao_id bigint NOT NULL REFERENCES silver.pessoa_observacao,
        lote_id uniqueidentifier NOT NULL REFERENCES ingestao.lote,
        codigo_entrega nvarchar(255) NOT NULL,
        conteudo_hash char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
        data_referencia datetimeoffset(7) NOT NULL,
        CONSTRAINT uq_confirmacao_pessoa_no_lote UNIQUE(lote_id,codigo_entrega)
    );
    CREATE INDEX ix_confirmacao_origem_data ON silver.pessoa_confirmacao_cadastral
        (pessoa_origem_id,data_referencia DESC,confirmacao_id) INCLUDE(pessoa_observacao_id);
    CREATE TABLE silver.pessoa_vigencia_legado(
        pessoa_origem_id bigint PRIMARY KEY REFERENCES silver.pessoa_origem,
        limite_anterior datetimeoffset(7) NULL
    );
    -- Conservar os recibos coerentes. Um lote incompleto ou um expurgo anterior
    -- impede atribuir vigência a partir do fragmento que restou.
    INSERT silver.pessoa_confirmacao_cadastral(pessoa_origem_id,pessoa_observacao_id,lote_id,codigo_entrega,conteudo_hash,data_referencia)
    SELECT p.pessoa_origem_id,p.pessoa_observacao_id,l.lote_id,i.codigo_origem,i.conteudo_hash,e.data_referencia
    FROM ingestao.item_processado i JOIN ingestao.lote l ON l.lote_id=i.lote_id
    JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id AND i.data_referencia=e.data_referencia
    JOIN silver.pessoa_observacao p ON p.pessoa_origem_id=i.pessoa_origem_id
        AND p.versao_interna=i.versao_interna AND p.conteudo_hash=i.conteudo_hash
    WHERE i.classe_item='PESSOA' AND l.status='PROCESSADO' AND e.status='PROCESSADA'
        AND (i.resultado='RETRANSMITIDO' OR (i.resultado IN ('INCLUIDO','VERSIONADO')
             AND p.lote_id=l.lote_id AND p.id_pessoa_entrega=i.codigo_origem AND p.source_as_of=e.data_referencia));
    ;WITH sistemas_incompletos AS (
        SELECT DISTINCT e.sistema_origem_id FROM ingestao.entrega e
        LEFT JOIN ingestao.lote l ON l.entrega_id=e.entrega_id
        WHERE (e.status NOT IN ('REJEITADA','QUARENTENA') OR l.status='PROCESSADO')
        AND (e.status<>'PROCESSADA' OR l.lote_id IS NULL OR l.status<>'PROCESSADO'
            OR l.lote_total<>(SELECT COUNT(*) FROM ingestao.lote z WHERE z.entrega_id=e.entrega_id)
            OR l.qtd_pessoas<>(SELECT COUNT(*) FROM ingestao.item_processado i WHERE i.lote_id=l.lote_id AND i.classe_item='PESSOA')
            OR EXISTS(SELECT 1 FROM ingestao.item_processado i WHERE i.lote_id=l.lote_id AND i.classe_item='PESSOA'
                AND i.pessoa_origem_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM silver.pessoa_confirmacao_cadastral c
                    WHERE c.lote_id=i.lote_id AND c.codigo_entrega=i.codigo_origem)))
    )
    INSERT silver.pessoa_vigencia_legado(pessoa_origem_id,limite_anterior)
    SELECT o.pessoa_origem_id,o.ultima_referencia_recebida
    FROM silver.pessoa_origem o WHERE EXISTS(SELECT 1 FROM silver.pessoa_observacao p
                                               WHERE p.pessoa_origem_id=o.pessoa_origem_id)
    AND (o.ultima_referencia_recebida IS NULL OR NOT EXISTS(SELECT 1 FROM silver.pessoa_confirmacao_cadastral c
            WHERE c.pessoa_origem_id=o.pessoa_origem_id AND c.data_referencia=o.ultima_referencia_recebida)
        OR EXISTS(SELECT 1 FROM silver.pessoa_observacao p WHERE p.pessoa_origem_id=o.pessoa_origem_id AND NOT EXISTS(
                SELECT 1 FROM silver.pessoa_confirmacao_cadastral c WHERE c.pessoa_observacao_id=p.pessoa_observacao_id
                  AND c.lote_id=p.lote_id AND c.codigo_entrega=p.id_pessoa_entrega AND c.data_referencia=p.source_as_of))
        OR EXISTS(SELECT 1 FROM sistemas_incompletos s WHERE s.sistema_origem_id=o.sistema_origem_id OR EXISTS(
            SELECT 1 FROM ref.sistema_origem_base_pessoa b WHERE b.sistema_origem_id=s.sistema_origem_id AND b.base_pessoa_origem_id=o.base_pessoa_origem_id)));
END;
COMMIT;
GO
CREATE OR ALTER FUNCTION silver.fn_vigencia_pessoa_cadastral(@origem bigint, @corte bigint)
RETURNS TABLE AS RETURN
(
    WITH maxima AS (
        SELECT MAX(c.data_referencia) AS data_referencia
        FROM silver.pessoa_confirmacao_cadastral c
        WHERE c.pessoa_origem_id=@origem AND (@corte IS NULL OR c.confirmacao_id<=@corte)
    ), vigentes AS (
        SELECT DISTINCT p.pessoa_observacao_id,c.conteudo_hash,p.cpf,p.data_nascimento,p.nome_cmp,p.nome_mae_cmp
        FROM maxima m JOIN silver.pessoa_confirmacao_cadastral c ON c.data_referencia=m.data_referencia
        JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=c.pessoa_observacao_id
        WHERE c.pessoa_origem_id=@origem AND (@corte IS NULL OR c.confirmacao_id<=@corte)
    ), sinais AS (
        SELECT v.*,u.quantidade,u.uuid_jornada FROM vigentes v OUTER APPLY(
            SELECT COUNT(DISTINCT i.valor_normalizado) AS quantidade,MIN(i.valor_normalizado) AS uuid_jornada
            FROM silver.pessoa_identificador_observacao i
            WHERE i.pessoa_observacao_id=v.pessoa_observacao_id AND i.tipo_identificador_codigo='UUID_JORNADA'
        ) u
    ), equivalencia AS (
        SELECT COUNT_BIG(*) AS n,CASE WHEN COUNT(DISTINCT cpf)>1 OR COUNT(DISTINCT data_nascimento)>1
               OR COUNT(DISTINCT nome_cmp COLLATE Latin1_General_100_BIN2)>1
               OR COUNT(DISTINCT nome_mae_cmp COLLATE Latin1_General_100_BIN2)>1
               OR COUNT(DISTINCT uuid_jornada)>1 THEN 1 ELSE 0 END AS contradicao,
            CASE WHEN COUNT_BIG(cpf) NOT IN (0,COUNT_BIG(*)) OR COUNT_BIG(data_nascimento) NOT IN (0,COUNT_BIG(*))
               OR COUNT_BIG(nome_cmp) NOT IN (0,COUNT_BIG(*)) OR COUNT_BIG(nome_mae_cmp) NOT IN (0,COUNT_BIG(*))
               OR COUNT_BIG(uuid_jornada) NOT IN (0,COUNT_BIG(*)) OR MAX(quantidade)>1 THEN 1 ELSE 0 END AS incompleto
        FROM sinais
    ), decisao AS (
        SELECT m.data_referencia, CASE
            WHEN l.pessoa_origem_id IS NOT NULL AND (l.limite_anterior IS NULL OR m.data_referencia IS NULL
                OR l.limite_anterior>=m.data_referencia) THEN 'LEGADO_INDETERMINADO'
            WHEN x.n=0 THEN 'SEM_CONFIRMACAO'
            WHEN x.contradicao=1 THEN 'EMPATE_CONTRADITORIO'
            WHEN x.incompleto=1 THEN 'EVIDENCIA_INCOMPLETA' ELSE 'VIGENTE' END AS estado
        FROM maxima m CROSS JOIN equivalencia x LEFT JOIN silver.pessoa_vigencia_legado l ON l.pessoa_origem_id=@origem
    )
    SELECT d.estado,d.data_referencia,r.pessoa_observacao_id
    FROM decisao d OUTER APPLY(
        SELECT TOP(1) v.pessoa_observacao_id FROM vigentes v
        JOIN silver.pessoa_confirmacao_cadastral c ON c.pessoa_observacao_id=v.pessoa_observacao_id
        JOIN ingestao.lote l ON l.lote_id=c.lote_id
        JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
        JOIN ref.gestor g ON g.gestor_id=e.gestor_id
        WHERE d.estado='VIGENTE' AND c.data_referencia=d.data_referencia AND (@corte IS NULL OR c.confirmacao_id<=@corte)
        ORDER BY v.conteudo_hash COLLATE Latin1_General_100_BIN2,g.codigo COLLATE Latin1_General_100_BIN2,
                 e.idempotency_key COLLATE Latin1_General_100_BIN2,l.lote_seq,c.codigo_entrega COLLATE Latin1_General_100_BIN2
    ) r
);
GO
