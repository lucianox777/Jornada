-- D5/D6. Materializar no mesmo corte do universo. Uma retransmissão pode
-- alterar a vigente sem avançar o high-watermark de pessoa_observacao.
IF OBJECT_ID(N'identidade.linkage_run_vigencia_origem',N'U') IS NULL
CREATE TABLE identidade.linkage_run_vigencia_origem(
    linkage_run_id uniqueidentifier NOT NULL REFERENCES identidade.linkage_run(linkage_run_id),
    pessoa_origem_id bigint NOT NULL REFERENCES silver.pessoa_origem(pessoa_origem_id),
    estado varchar(32) NOT NULL,
    data_referencia_maxima datetimeoffset(7) NULL,
    quantidade_confirmacoes bigint NOT NULL,
    quantidade_versoes_maxima bigint NOT NULL,
    CONSTRAINT pk_run_vigencia PRIMARY KEY(linkage_run_id,pessoa_origem_id),
    CONSTRAINT ck_run_vigencia_estado CHECK(estado IN(
        'VIGENTE_NO_RUN','EVIDENCIA_INCOMPLETA','EMPATE_CONTRADITORIO','VIGENTE_FORA_DO_RUN'))
);
GO
IF OBJECT_ID(N'identidade.linkage_run_vigencia_versao',N'U') IS NULL
CREATE TABLE identidade.linkage_run_vigencia_versao(
    linkage_run_id uniqueidentifier NOT NULL,
    pessoa_origem_id bigint NOT NULL,
    pessoa_observacao_id bigint NOT NULL REFERENCES silver.pessoa_observacao(pessoa_observacao_id),
    conteudo_hash char(64) COLLATE Latin1_General_100_BIN2 NOT NULL,
    item_confirmacao_id bigint NOT NULL,
    ordem_confirmacao bigint NOT NULL,
    CONSTRAINT pk_run_vigencia_versao PRIMARY KEY(linkage_run_id,pessoa_origem_id,pessoa_observacao_id),
    CONSTRAINT fk_run_vigencia_versao FOREIGN KEY(linkage_run_id,pessoa_origem_id)
        REFERENCES identidade.linkage_run_vigencia_origem(linkage_run_id,pessoa_origem_id)
);
GO
CREATE OR ALTER TRIGGER identidade.tr_run_vigencia_origem_imutavel
ON identidade.linkage_run_vigencia_origem INSTEAD OF UPDATE, DELETE
AS THROW 52988,'DT-10: corte de vigencia imutavel.',1;
GO
CREATE OR ALTER TRIGGER identidade.tr_run_vigencia_versao_imutavel
ON identidade.linkage_run_vigencia_versao INSTEAD OF UPDATE, DELETE
AS THROW 52988,'DT-10: versoes no corte de vigencia imutaveis.',1;
GO

CREATE OR ALTER PROCEDURE identidade.sp_capturar_vigencia_cadastral_linkage
    @run uniqueidentifier, @replay_de uniqueidentifier=NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;
    IF @@TRANCOUNT=0 OR NOT EXISTS(
        SELECT 1 FROM identidade.linkage_run WITH(UPDLOCK,HOLDLOCK)
        WHERE linkage_run_id=@run AND status='PREPARANDO'
          AND ((tipo_run='REPLAY' AND @replay_de IS NOT NULL) OR (tipo_run<>'REPLAY' AND @replay_de IS NULL)))
        THROW 52987,'DT-10: captura exige preparacao transacional do universo.',1;
    IF EXISTS(SELECT 1 FROM identidade.linkage_run_vigencia_origem WITH(HOLDLOCK) WHERE linkage_run_id=@run)
        THROW 52988,'DT-10: corte de vigencia ja capturado.',1;

    SELECT DISTINCT p.pessoa_origem_id
    INTO #origens
    FROM identidade.linkage_run_item i WITH(HOLDLOCK)
    JOIN silver.pessoa_observacao p WITH(HOLDLOCK) ON p.pessoa_observacao_id=i.pessoa_observacao_id
    WHERE i.linkage_run_id=@run AND p.pessoa_origem_id IS NOT NULL;
    CREATE UNIQUE CLUSTERED INDEX ix_origens ON #origens(pessoa_origem_id);

    IF @replay_de IS NOT NULL
    BEGIN
        IF @replay_de=@run
           OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run src WITH(HOLDLOCK)
               JOIN identidade.linkage_run dst ON dst.linkage_run_id=@run
                   AND dst.modelo_id=src.modelo_id AND dst.modelo_versao=src.modelo_versao
               WHERE src.linkage_run_id=@replay_de)
           OR EXISTS(SELECT pessoa_observacao_id FROM identidade.linkage_run_item WHERE linkage_run_id=@run
                     EXCEPT SELECT pessoa_observacao_id FROM identidade.linkage_run_item WHERE linkage_run_id=@replay_de)
           OR EXISTS(SELECT pessoa_observacao_id FROM identidade.linkage_run_item WHERE linkage_run_id=@replay_de
                     EXCEPT SELECT pessoa_observacao_id FROM identidade.linkage_run_item WHERE linkage_run_id=@run)
            THROW 52987,'DT-10: replay de vigencia requer modelo e universo identicos ao run fonte.',1;
        -- Origem de run legado sem corte persistido nunca é reconstruída do presente.
        INSERT identidade.linkage_run_vigencia_origem
        SELECT @run,o.pessoa_origem_id,COALESCE(v.estado,'EVIDENCIA_INCOMPLETA'),
               v.data_referencia_maxima,COALESCE(v.quantidade_confirmacoes,0),COALESCE(v.quantidade_versoes_maxima,0)
        FROM #origens o LEFT JOIN identidade.linkage_run_vigencia_origem v
          ON v.linkage_run_id=@replay_de AND v.pessoa_origem_id=o.pessoa_origem_id;
        INSERT identidade.linkage_run_vigencia_versao
        SELECT @run,v.pessoa_origem_id,v.pessoa_observacao_id,v.conteudo_hash,v.item_confirmacao_id,v.ordem_confirmacao
        FROM identidade.linkage_run_vigencia_versao v JOIN #origens o ON o.pessoa_origem_id=v.pessoa_origem_id
        WHERE v.linkage_run_id=@replay_de;
        RETURN;
    END;
    IF NOT EXISTS(SELECT 1 FROM #origens) RETURN;

    -- Reconciliar também lotes sem nenhuma observação nova. Recibos perdidos
    -- nesses lotes não são recuperáveis a partir do histórico Silver da origem.
    SELECT l.lote_id, l.entrega_id, l.lote_seq, l.lote_total,l.status,l.qtd_pessoas,
           COUNT_BIG(ip.item_processado_id) AS recibos
    INTO #lotes
    FROM ingestao.lote l WITH(HOLDLOCK)
    LEFT JOIN ingestao.item_processado ip WITH(HOLDLOCK) ON ip.lote_id=l.lote_id AND ip.classe_item='PESSOA'
    GROUP BY l.lote_id,l.entrega_id,l.lote_seq,l.lote_total,l.status,l.qtd_pessoas;
    CREATE UNIQUE CLUSTERED INDEX ix_lotes ON #lotes(entrega_id,lote_seq);
    CREATE UNIQUE NONCLUSTERED INDEX ix_lotes_id ON #lotes(lote_id);
    SELECT DISTINCT e.sistema_origem_id INTO #sistemas_incompletos
    FROM ingestao.entrega e WITH(HOLDLOCK)
    LEFT JOIN #lotes l ON l.entrega_id=e.entrega_id
    WHERE e.status NOT IN ('REJEITADA','QUARENTENA') OR l.status='PROCESSADO'
    GROUP BY e.sistema_origem_id,e.entrega_id,e.status
    HAVING e.status<>'PROCESSADA' OR COUNT_BIG(l.lote_id)=0 OR COUNT_BIG(l.lote_id)<>MAX(l.lote_total)
        OR MIN(l.lote_seq)<>1 OR MAX(l.lote_seq)<>MAX(l.lote_total) OR MIN(l.lote_total)<>MAX(l.lote_total)
        OR MAX(CASE WHEN l.status<>'PROCESSADO' OR l.qtd_pessoas<>l.recibos THEN 1 ELSE 0 END)=1;

    SELECT v.pessoa_origem_id,v.pessoa_observacao_id,v.versao_interna,v.lote_id,v.id_pessoa_entrega,
           v.conteudo_hash,v.source_as_of,v.cpf,v.nome_cmp,v.nome_mae_cmp,v.data_nascimento
    INTO #versoes
    FROM #origens o JOIN silver.pessoa_observacao v WITH(HOLDLOCK) ON v.pessoa_origem_id=o.pessoa_origem_id;
    CREATE UNIQUE CLUSTERED INDEX ix_versoes ON #versoes(pessoa_origem_id,versao_interna);

    SELECT ip.pessoa_origem_id,ip.item_processado_id,ip.data_referencia,ip.resultado,ip.conteudo_hash,
           v.pessoa_observacao_id,ip.lote_id,ip.codigo_origem,e.sistema_origem_id,
           g.codigo AS gestor,e.idempotency_key,l.lote_seq,
           CASE WHEN v.pessoa_observacao_id IS NOT NULL AND ip.data_referencia=e.data_referencia
                 AND l.status='PROCESSADO' AND e.status='PROCESSADA'
                 AND (ip.resultado='RETRANSMITIDO' OR (ip.resultado IN ('INCLUIDO','VERSIONADO')
                    AND v.lote_id=ip.lote_id AND v.id_pessoa_entrega=ip.codigo_origem
                    AND v.source_as_of=e.data_referencia))
                THEN 1 ELSE 0 END AS coerente
    INTO #itens
    FROM #origens o JOIN ingestao.item_processado ip WITH(HOLDLOCK) ON ip.pessoa_origem_id=o.pessoa_origem_id
    JOIN #lotes l ON l.lote_id=ip.lote_id
    JOIN ingestao.entrega e WITH(HOLDLOCK) ON e.entrega_id=l.entrega_id
    JOIN ref.gestor g WITH(HOLDLOCK) ON g.gestor_id=e.gestor_id
    LEFT JOIN #versoes v ON v.pessoa_origem_id=ip.pessoa_origem_id AND v.versao_interna=ip.versao_interna
        AND v.conteudo_hash=ip.conteudo_hash COLLATE Latin1_General_100_BIN2
    WHERE ip.classe_item='PESSOA';
    CREATE CLUSTERED INDEX ix_itens ON #itens(pessoa_origem_id,pessoa_observacao_id,data_referencia);

    SELECT pessoa_origem_id,COUNT_BIG(*) AS quantidade,MAX(data_referencia) AS maxima,MIN(coerente) AS coerente
    INTO #datas FROM #itens GROUP BY pessoa_origem_id;

    SELECT DISTINCT v.pessoa_origem_id INTO #sem_recibo
    FROM #versoes v WHERE NOT EXISTS(
        SELECT 1 FROM #itens ip WHERE ip.pessoa_origem_id=v.pessoa_origem_id
            AND ip.pessoa_observacao_id=v.pessoa_observacao_id AND ip.coerente=1
            AND ip.resultado IN ('INCLUIDO','VERSIONADO') AND ip.lote_id=v.lote_id AND ip.codigo_origem=v.id_pessoa_entrega AND ip.data_referencia=v.source_as_of);

    -- Todos os conteúdos na data máxima, mesmo os excluídos pelo filtro do Runner.
    ;WITH confirmacoes AS (
        SELECT i.*,ROW_NUMBER() OVER(PARTITION BY i.pessoa_origem_id,i.pessoa_observacao_id
            ORDER BY i.gestor COLLATE Latin1_General_100_BIN2,i.idempotency_key COLLATE Latin1_General_100_BIN2,
                     i.lote_seq,i.codigo_origem COLLATE Latin1_General_100_BIN2) AS posicao
        FROM #itens i JOIN #datas d ON d.pessoa_origem_id=i.pessoa_origem_id AND d.maxima=i.data_referencia
        WHERE i.coerente=1
    )
    SELECT v.*,c.item_processado_id,
           DENSE_RANK() OVER(PARTITION BY c.pessoa_origem_id ORDER BY
               c.gestor COLLATE Latin1_General_100_BIN2,c.idempotency_key COLLATE Latin1_General_100_BIN2,
               c.lote_seq,c.codigo_origem COLLATE Latin1_General_100_BIN2) AS ordem_confirmacao,
           CASE WHEN ri.pessoa_observacao_id IS NULL THEN 0 ELSE 1 END AS no_run,
           u.quantidade AS uuids_jornada,u.valor AS uuid_jornada
    INTO #maximas
    FROM confirmacoes c JOIN #versoes v ON v.pessoa_observacao_id=c.pessoa_observacao_id
    LEFT JOIN identidade.linkage_run_item ri WITH(HOLDLOCK) ON ri.linkage_run_id=@run AND ri.pessoa_observacao_id=v.pessoa_observacao_id
    OUTER APPLY(SELECT COUNT_BIG(DISTINCT valor_normalizado) AS quantidade,MIN(valor_normalizado) AS valor
                FROM silver.pessoa_identificador_observacao WITH(HOLDLOCK)
                WHERE pessoa_observacao_id=v.pessoa_observacao_id AND tipo_identificador_codigo='UUID_JORNADA') u
    WHERE c.posicao=1;
    SELECT pessoa_origem_id, COUNT_BIG(*) AS versoes, MIN(no_run) AS todas_no_run,
        CASE WHEN COUNT_BIG(DISTINCT cpf)>1 OR COUNT_BIG(DISTINCT data_nascimento)>1
               OR COUNT_BIG(DISTINCT nome_cmp COLLATE Latin1_General_100_BIN2)>1
               OR COUNT_BIG(DISTINCT nome_mae_cmp COLLATE Latin1_General_100_BIN2)>1
               OR COUNT_BIG(DISTINCT uuid_jornada)>1 THEN 1 ELSE 0 END AS contraditorio,
        CASE WHEN COUNT_BIG(cpf) NOT IN (0,COUNT_BIG(*)) OR COUNT_BIG(data_nascimento) NOT IN (0,COUNT_BIG(*))
               OR COUNT_BIG(nome_cmp) NOT IN (0,COUNT_BIG(*)) OR COUNT_BIG(nome_mae_cmp) NOT IN (0,COUNT_BIG(*))
               OR COUNT_BIG(uuid_jornada) NOT IN (0,COUNT_BIG(*)) OR MAX(uuids_jornada)>1
               THEN 1 ELSE 0 END AS incompleto
    INTO #empates FROM #maximas GROUP BY pessoa_origem_id;

    INSERT identidade.linkage_run_vigencia_origem
    SELECT @run,o.pessoa_origem_id,
        CASE WHEN d.quantidade IS NULL OR d.coerente=0 OR faltante.pessoa_origem_id IS NOT NULL
                  OR EXISTS(SELECT 1 FROM #sistemas_incompletos s
                        WHERE s.sistema_origem_id=o.sistema_origem_id OR EXISTS(
                            SELECT 1 FROM ref.sistema_origem_base_pessoa b WITH(HOLDLOCK)
                            WHERE b.sistema_origem_id=s.sistema_origem_id AND b.base_pessoa_origem_id=o.base_pessoa_origem_id)
                        OR EXISTS(SELECT 1 FROM #itens i WHERE i.pessoa_origem_id=o.pessoa_origem_id
                                    AND i.sistema_origem_id=s.sistema_origem_id))
             THEN 'EVIDENCIA_INCOMPLETA'
             WHEN x.contraditorio=1 THEN 'EMPATE_CONTRADITORIO'
             WHEN x.incompleto=1 OR x.versoes IS NULL THEN 'EVIDENCIA_INCOMPLETA'
             WHEN x.todas_no_run=0 THEN 'VIGENTE_FORA_DO_RUN' ELSE 'VIGENTE_NO_RUN' END,
        d.maxima,COALESCE(d.quantidade,0),COALESCE(x.versoes,0)
    FROM #origens r JOIN silver.pessoa_origem o WITH(HOLDLOCK) ON o.pessoa_origem_id=r.pessoa_origem_id
    LEFT JOIN #datas d ON d.pessoa_origem_id=r.pessoa_origem_id
    LEFT JOIN #empates x ON x.pessoa_origem_id=r.pessoa_origem_id
    LEFT JOIN #sem_recibo faltante ON faltante.pessoa_origem_id=r.pessoa_origem_id;
    INSERT identidade.linkage_run_vigencia_versao
    SELECT @run,pessoa_origem_id,pessoa_observacao_id,conteudo_hash,item_processado_id,ordem_confirmacao FROM #maximas;
END;
GO

-- Avaliar a concordância depois do score e antes de propagar decisões. A
-- equivalência cadastral já foi avaliada no corte materializado. A igualdade
-- de destino aqui inclui a ausência de destino.
CREATE OR ALTER FUNCTION identidade.fn_vigencia_publicacao_linkage(@run uniqueidentifier)
RETURNS TABLE AS RETURN
(
    WITH resultados AS (
        SELECT v.pessoa_origem_id,v.pessoa_observacao_id,v.conteudo_hash,v.ordem_confirmacao,
               r.linkage_resultado_id,r.status,r.pessoa_uuid_resolvido,r.resultado_publicacao,
               r.status_publicacao,r.pessoa_uuid_publicado,
               ROW_NUMBER() OVER(PARTITION BY v.pessoa_origem_id ORDER BY v.conteudo_hash,v.ordem_confirmacao) AS ordem
        FROM identidade.linkage_run_vigencia_versao v
        LEFT JOIN identidade.linkage_resultado r ON r.linkage_run_id=v.linkage_run_id
            AND r.pessoa_observacao_id=v.pessoa_observacao_id
        WHERE v.linkage_run_id=@run
    ), consenso AS (
        SELECT pessoa_origem_id,
               MAX(CASE WHEN ordem=1 THEN pessoa_observacao_id END) AS representante,
               COUNT_BIG(*) AS versoes,
               COUNT_BIG(CASE WHEN resultado_publicacao IS NOT NULL AND status_publicacao IS NOT NULL THEN 1 END) AS avaliadas,
               CASE WHEN COUNT_BIG(DISTINCT status)>1 OR COUNT_BIG(DISTINCT resultado_publicacao)>1
                          OR COUNT_BIG(DISTINCT status_publicacao)>1
                          OR COUNT_BIG(DISTINCT pessoa_uuid_resolvido)>1
                          OR COUNT_BIG(pessoa_uuid_resolvido) NOT IN (0,COUNT_BIG(*))
                          OR COUNT_BIG(DISTINCT pessoa_uuid_publicado)>1
                          OR COUNT_BIG(pessoa_uuid_publicado) NOT IN (0,COUNT_BIG(*))
                    THEN 1 ELSE 0 END AS diverge
        FROM resultados GROUP BY pessoa_origem_id
    ), avaliacao AS (
        SELECT o.pessoa_origem_id,c.representante,
               CASE WHEN o.estado<>'VIGENTE_NO_RUN' THEN o.estado
                    WHEN c.versoes IS NULL OR c.versoes<>o.quantidade_versoes_maxima OR c.avaliadas<>c.versoes
                         THEN 'EVIDENCIA_INCOMPLETA'
                    WHEN c.diverge=1 THEN 'DECISOES_DIVERGENTES'
                    ELSE 'VIGENTE_NO_RUN' END AS estado
        FROM identidade.linkage_run_vigencia_origem o
        LEFT JOIN consenso c ON c.pessoa_origem_id=o.pessoa_origem_id
        WHERE o.linkage_run_id=@run
    )
    SELECT pessoa_origem_id,estado,
           CASE WHEN estado='VIGENTE_NO_RUN' THEN representante END AS representante_observacao_id
    FROM avaliacao
);
GO
