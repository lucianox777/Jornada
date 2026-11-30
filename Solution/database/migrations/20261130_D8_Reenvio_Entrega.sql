-- D8. Manter os recibos históricos e vincular chaves alternativas ao recibo original do gestor.
IF OBJECT_ID(N'ingestao.entrega_chave_reenvio', N'U') IS NULL
    CREATE TABLE ingestao.entrega_chave_reenvio(
        gestor_id BIGINT NOT NULL,
        chave_reenvio NVARCHAR(200) NOT NULL,
        chave_original NVARCHAR(200) NOT NULL,
        CONSTRAINT pk_entrega_chave_reenvio PRIMARY KEY (gestor_id, chave_reenvio),
        CONSTRAINT fk_entrega_chave_original FOREIGN KEY (gestor_id, chave_original)
            REFERENCES ingestao.entrega(gestor_id, idempotency_key) ON DELETE CASCADE,
        CONSTRAINT ck_entrega_chave_reenvio_distinta CHECK (chave_reenvio <> chave_original)
    );
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'ingestao.entrega') AND name=N'IX_entrega_gestor_sha_recebido')
    CREATE INDEX IX_entrega_gestor_sha_recebido
        ON ingestao.entrega(gestor_id, payload_sha256, recebido_em, entrega_id);
GO
