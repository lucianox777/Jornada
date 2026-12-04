-- A7. A confirmação sobrevive à retenção dos recibos detalhados de ingestão.
SET XACT_ABORT ON;
IF COL_LENGTH(N'ingestao.item_processado',N'data_referencia_cadastral') IS NULL
    ALTER TABLE ingestao.item_processado ADD data_referencia_cadastral datetimeoffset(7) NULL,
        CONSTRAINT ck_item_carimbo_cadastral CHECK(data_referencia_cadastral IS NULL OR (classe_item='PESSOA' AND data_referencia_cadastral<=data_referencia));
GO
BEGIN TRANSACTION;
IF OBJECT_ID('silver.pessoa_confirmacao_cadastral','U') IS NULL
BEGIN
    CREATE TABLE silver.pessoa_confirmacao_cadastral(
        confirmacao_id bigint IDENTITY PRIMARY KEY,
        -- O identificador do recibo sobrevive ao expurgo do detalhe operacional.
        item_processado_id bigint NOT NULL UNIQUE,
        pessoa_origem_id bigint NOT NULL REFERENCES silver.pessoa_origem,
        pessoa_observacao_id bigint NOT NULL REFERENCES silver.pessoa_observacao,
        lote_id uniqueidentifier NOT NULL REFERENCES ingestao.lote,
        codigo_entrega nvarchar(255) NOT NULL,
        conteudo_hash char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
        data_referencia datetimeoffset(7) NOT NULL,
        recebido_em datetimeoffset(7) NOT NULL,
        ordinal_admissao bigint NULL CHECK (ordinal_admissao>0),
        CONSTRAINT uq_confirmacao_pessoa_no_lote UNIQUE(lote_id,codigo_entrega)
    );
    CREATE INDEX ix_confirmacao_origem_data ON silver.pessoa_confirmacao_cadastral
        (pessoa_origem_id,data_referencia DESC,recebido_em DESC,ordinal_admissao DESC)
        INCLUDE(confirmacao_id,pessoa_observacao_id,conteudo_hash);
    CREATE TABLE silver.pessoa_vigencia_legado(
        pessoa_origem_id bigint PRIMARY KEY REFERENCES silver.pessoa_origem,
        limite_anterior datetimeoffset(7) NULL
    );
    -- Conservar os recibos coerentes. Um lote incompleto ou um expurgo anterior
    -- impede atribuir vigência a partir do fragmento que restou.
    INSERT silver.pessoa_confirmacao_cadastral(pessoa_origem_id,pessoa_observacao_id,lote_id,codigo_entrega,conteudo_hash,data_referencia,recebido_em,item_processado_id)
    SELECT p.pessoa_origem_id,p.pessoa_observacao_id,l.lote_id,i.codigo_origem,i.conteudo_hash,e.data_referencia,e.recebido_em,i.item_processado_id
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
-- A base sem fila conserva o horário original. A instalação da fila DEV fornece
-- a admissão corrente, inclusive a nova chegada autorizada após QUARENTENA.
IF OBJECT_ID(N'ingestao.v_admissao_cadastral',N'V') IS NULL
    EXEC(N'CREATE VIEW ingestao.v_admissao_cadastral AS
        SELECT entrega_id,recebido_em,CAST(NULL AS bigint) ordinal_admissao FROM ingestao.entrega');
GO
CREATE OR ALTER FUNCTION silver.fn_vigencia_pessoa_cadastral(@origem bigint, @corte bigint)
RETURNS TABLE AS RETURN
(
    -- O índice mantém a precedência transacionalmente na inserção da confirmação.
    -- WITH TIES só alcança a mesma admissão ou um empate legado sem ordinal.
    WITH ultimas AS (
        SELECT TOP(1) WITH TIES c.data_referencia,c.pessoa_observacao_id,c.confirmacao_id
        FROM silver.pessoa_confirmacao_cadastral c
        WHERE c.pessoa_origem_id=@origem AND (@corte IS NULL OR c.confirmacao_id<=@corte)
        ORDER BY c.data_referencia DESC,c.recebido_em DESC,c.ordinal_admissao DESC
    ), atual AS (
        SELECT MAX(data_referencia) data_referencia,MIN(pessoa_observacao_id) observacao,
               MAX(pessoa_observacao_id) ultima_observacao,MAX(confirmacao_id) confirmacao_id FROM ultimas
    )
    SELECT s.estado,a.data_referencia,
           CASE WHEN s.estado='VIGENTE' THEN a.observacao END pessoa_observacao_id,
           CASE WHEN s.estado='VIGENTE' THEN a.confirmacao_id END confirmacao_id
    FROM atual a LEFT JOIN silver.pessoa_vigencia_legado l ON l.pessoa_origem_id=@origem
    CROSS APPLY(VALUES(CASE
        WHEN l.pessoa_origem_id IS NOT NULL AND (l.limite_anterior IS NULL OR a.data_referencia IS NULL
            OR l.limite_anterior>=a.data_referencia) THEN 'LEGADO_INDETERMINADO'
        WHEN a.observacao IS NULL THEN 'SEM_CONFIRMACAO'
        WHEN a.observacao<>a.ultima_observacao THEN 'ADMISSAO_INDETERMINADA'
        ELSE 'VIGENTE' END)) s(estado)
);
GO
CREATE OR ALTER TRIGGER silver.tr_confirmacao_cadastral_imutavel
ON silver.pessoa_confirmacao_cadastral INSTEAD OF UPDATE,DELETE AS
    THROW 52966,'A7: confirmacao cadastral imutavel.',1;
GO
CREATE OR ALTER TRIGGER silver.tr_observacao_source_as_of_imutavel
ON silver.pessoa_observacao AFTER UPDATE AS
BEGIN
    IF UPDATE(source_as_of) AND EXISTS(
        SELECT 1 FROM inserted i JOIN deleted d ON d.pessoa_observacao_id=i.pessoa_observacao_id
        WHERE CONVERT(varbinary(16),i.source_as_of)<>CONVERT(varbinary(16),d.source_as_of))
        THROW 52966,'A7: carimbo original da observacao imutavel.',1;
END;
GO
