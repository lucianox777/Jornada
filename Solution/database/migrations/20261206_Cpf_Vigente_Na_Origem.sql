SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET XACT_ABORT ON;
BEGIN TRANSACTION;
GO
-- O ledger progressivo mantém o antes/depois. Este conjunto fixa, no instante
-- da reancoragem, as origens que o Runner pode reavaliar por causa dela.
IF OBJECT_ID(N'identidade.reancoragem_cpf_origem',N'U') IS NULL
BEGIN
    CREATE TABLE identidade.reancoragem_cpf_origem(
        evento_id uniqueidentifier PRIMARY KEY REFERENCES identidade.pessoa_origem_progressiva_evento(evento_id),
        lote_id uniqueidentifier NOT NULL,
        observacao_recebida bigint NOT NULL REFERENCES silver.pessoa_observacao(pessoa_observacao_id),
        confirmacao_vigente bigint NOT NULL REFERENCES silver.pessoa_confirmacao_cadastral(confirmacao_id),
        uuid_anterior uniqueidentifier NOT NULL REFERENCES identidade.pessoa(pessoa_uuid),
        uuid_destino uniqueidentifier NOT NULL REFERENCES identidade.pessoa(pessoa_uuid),
        CONSTRAINT uq_reancoragem_cpf_admissao UNIQUE(lote_id,observacao_recebida)
    );
END;
IF OBJECT_ID(N'identidade.reavaliacao_origem_apos_cpf',N'U') IS NULL
BEGIN
    CREATE TABLE identidade.reavaliacao_origem_apos_cpf(
        evento_id uniqueidentifier NOT NULL REFERENCES identidade.pessoa_origem_progressiva_evento(evento_id),
        pessoa_origem_id bigint NOT NULL REFERENCES identidade.pessoa_origem_progressiva(pessoa_origem_id),
        entrega_id uniqueidentifier NOT NULL,
        uuid_antes uniqueidentifier NOT NULL REFERENCES identidade.pessoa(pessoa_uuid),
        versao_antes bigint NOT NULL,
        CONSTRAINT pk_reavaliacao_origem_apos_cpf PRIMARY KEY(evento_id,pessoa_origem_id)
    );
    CREATE INDEX ix_reavaliacao_cpf_entrega ON identidade.reavaliacao_origem_apos_cpf(entrega_id,pessoa_origem_id);
END;
GO
IF OBJECT_ID(N'identidade.reavaliacao_cpf_run',N'U') IS NULL
BEGIN
    CREATE TABLE identidade.reavaliacao_cpf_run(
        linkage_run_id uniqueidentifier NOT NULL REFERENCES identidade.linkage_run(linkage_run_id),
        evento_id uniqueidentifier NOT NULL,
        pessoa_origem_id bigint NOT NULL,
        observacao_vigente bigint NOT NULL REFERENCES silver.pessoa_observacao(pessoa_observacao_id),
        CONSTRAINT pk_reavaliacao_cpf_run PRIMARY KEY(linkage_run_id,pessoa_origem_id,evento_id),
        CONSTRAINT fk_reavaliacao_cpf_causa FOREIGN KEY(evento_id,pessoa_origem_id)
            REFERENCES identidade.reavaliacao_origem_apos_cpf(evento_id,pessoa_origem_id)
    );
END;
GO
-- Fixar a origem vigente e todas as reancoragens que a incluíram neste corte.
CREATE OR ALTER PROCEDURE identidade.sp_capturar_reavaliacao_cpf
    @run uniqueidentifier,@entrega uniqueidentifier,@resolvidas bigint OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    IF @@TRANCOUNT=0 OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run WHERE linkage_run_id=@run
        AND tipo_run='INCREMENTAL' AND modelo_versao=9 AND correlation_id=@entrega AND solicitado_por=N'V9_DEV_QUEUE' AND status='PREPARANDO')
        THROW 52994,'Reavaliacao CPF fora do run incremental da entrega.',1;
    INSERT identidade.reavaliacao_cpf_run(linkage_run_id,evento_id,pessoa_origem_id,observacao_vigente)
    SELECT @run,a.evento_id,a.pessoa_origem_id,vig.pessoa_observacao_id
    FROM identidade.reavaliacao_origem_apos_cpf a
    JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=a.pessoa_origem_id
        AND p.versao=a.versao_antes AND p.canonical_uuid=a.uuid_antes AND p.estado='REFERENCIA'
    CROSS APPLY silver.fn_vigencia_pessoa_cadastral(a.pessoa_origem_id,NULL) vig
    JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=vig.pessoa_observacao_id
    WHERE a.entrega_id=@entrega AND vig.estado='VIGENTE' AND po.cpf IS NULL
        AND NOT EXISTS(SELECT 1 FROM silver.pessoa_observacao obs JOIN identidade.vinculo_fonte f
            ON f.pessoa_observacao_id=obs.pessoa_observacao_id
            WHERE obs.pessoa_origem_id=a.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
                (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'));
    INSERT identidade.linkage_run_item(linkage_run_id,pessoa_observacao_id)
    SELECT DISTINCT @run,r.observacao_vigente FROM identidade.reavaliacao_cpf_run r
    WHERE r.linkage_run_id=@run AND NOT EXISTS(SELECT 1 FROM identidade.linkage_run_item i
        WHERE i.linkage_run_id=@run AND i.pessoa_observacao_id=r.observacao_vigente);
    SELECT @resolvidas=COUNT_BIG(*) FROM (
        SELECT DISTINCT observacao_vigente FROM identidade.reavaliacao_cpf_run WHERE linkage_run_id=@run
    ) a JOIN identidade.v_vinculo_corrente v ON v.pessoa_observacao_id=a.observacao_vigente
    WHERE v.status=N'RESOLVIDO';
END;
GO
-- A7 escolhe a versão. A reserva permanente do CPF continua a ser feita
-- pelo mesmo writer do Processor. Uma observação histórica não elege destino.
CREATE OR ALTER PROCEDURE identidade.sp_aplicar_cpf_vigente_origem
    @origem bigint,
    @observacao bigint,
    @lote uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    IF @@TRANCOUNT=0 THROW 52994,'A reancoragem deve integrar a transacao de ingestao.',1;

    DECLARE @observacao_vigente bigint,@confirmacao bigint,@destino uniqueidentifier,
            @vigencia varchar(30),@atual uniqueidentifier,@inicial uniqueidentifier,
            @estado varchar(20),@versao bigint,@politica nvarchar(120);
    SELECT @atual=canonical_uuid,@inicial=initial_uuid,@versao=versao,@estado=estado
    FROM identidade.pessoa_origem_progressiva WITH(UPDLOCK,HOLDLOCK) WHERE pessoa_origem_id=@origem;
    IF NOT EXISTS(SELECT 1 FROM silver.pessoa_confirmacao_cadastral
        WHERE lote_id=@lote AND pessoa_origem_id=@origem AND pessoa_observacao_id=@observacao)
        THROW 52966,'Reancoragem sem confirmacao da observacao na admissao.',1;
    IF EXISTS(SELECT 1 FROM identidade.reancoragem_cpf_origem
        WHERE lote_id=@lote AND observacao_recebida=@observacao) RETURN;
    IF @versao IS NULL RETURN;
    SELECT @observacao_vigente=pessoa_observacao_id,@confirmacao=confirmacao_id,@vigencia=estado
    FROM silver.fn_vigencia_pessoa_cadastral(@origem,NULL);
    IF @vigencia<>'VIGENTE' RETURN;
    SELECT @destino=a.pessoa_uuid
    FROM silver.pessoa_observacao o
    JOIN identidade.cpf_ancora a ON a.cpf=o.cpf COLLATE Latin1_General_100_BIN2
    JOIN identidade.vinculo_fonte v ON v.pessoa_observacao_id=o.pessoa_observacao_id
        AND v.ativo=1 AND v.pessoa_uuid=a.pessoa_uuid AND v.status='RESOLVIDO'
        AND v.metodo_resolucao='CPF_DETERMINISTICO'
    WHERE o.pessoa_observacao_id=@observacao_vigente AND o.pessoa_origem_id=@origem;
    -- Uma chegada atrasada não reapresenta o CPF antigo como vigente. Uma origem
    -- já ancorada mantém a referência mesmo quando a confirmação mais recente omite CPF.
    IF @destino IS NULL AND @estado='REFERENCIA' AND @observacao<>@observacao_vigente
       AND EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva_evento e
           JOIN identidade.cpf_ancora a ON a.pessoa_uuid=e.canonical_uuid
           WHERE e.pessoa_origem_id=@origem AND e.versao=@versao
             AND e.politica_versao IN(N'CPF_ANCORA_V1',N'CPF_VIGENTE_NA_ORIGEM_D'))
        SET @destino=@atual;
    IF @destino IS NULL RETURN;

    SELECT @politica=politica_versao FROM identidade.pessoa_origem_progressiva_evento
    WHERE pessoa_origem_id=@origem AND versao=@versao;
    IF @estado='REFERENCIA' AND @atual=@destino AND (
        @politica=N'CPF_VIGENTE_NA_ORIGEM_D' OR NOT EXISTS(
            SELECT 1 FROM identidade.vinculo_fonte v JOIN silver.pessoa_observacao po
                ON po.pessoa_observacao_id=v.pessoa_observacao_id
            WHERE po.pessoa_observacao_id=@observacao AND po.pessoa_origem_id=@origem
              AND v.ativo=1 AND v.status=N'RESOLVIDO' AND v.pessoa_uuid<>@destino
            UNION ALL
            SELECT 1 FROM silver.pessoa_observacao po JOIN identidade.v_vinculo_corrente v
                ON v.pessoa_observacao_id=po.pessoa_observacao_id
            WHERE po.pessoa_origem_id=@origem AND v.status=N'RESOLVIDO' AND v.pessoa_uuid<>@destino)) RETURN;

    IF @estado<>'REFERENCIA'
    BEGIN
        EXEC identidade.sp_publicar_referencia_progressiva_deterministica @origem,@destino,
            N'CPF_ANCORA_DETERMINISTICA',N'CPF_ANCORA_V1',@versao OUTPUT;
        RETURN;
    END;

    -- A composição governada usa o mesmo lock por referência. Adquirir ambos
    -- em ordem estável, inclusive em correções simultâneas de origens distintas.
    DECLARE @primeiro uniqueidentifier=IIF(@atual<@destino,@atual,@destino),
            @segundo uniqueidentifier=IIF(@atual<@destino,@destino,@atual),
            @lock int,@recurso nvarchar(255);
    SET @recurso=N'JORNADA:COMPOSICAO:REF:'+LOWER(CONVERT(nvarchar(36),@primeiro));
    EXEC @lock=sys.sp_getapplock @Resource=@recurso,@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=30000;
    IF @lock<0 THROW 51511,'Falha ao serializar as referencias afetadas.',1;
    IF @segundo<>@primeiro
    BEGIN
        SET @recurso=N'JORNADA:COMPOSICAO:REF:'+LOWER(CONVERT(nvarchar(36),@segundo));
        EXEC @lock=sys.sp_getapplock @Resource=@recurso,@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=30000;
        IF @lock<0 THROW 51511,'Falha ao serializar as referencias afetadas.',1;
    END;
    DECLARE @evento uniqueidentifier=NEWID();
    DECLARE @agora datetimeoffset(7)=TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00');
    INSERT identidade.pessoa_origem_progressiva_evento(evento_id,pessoa_origem_id,versao,tipo,estado,
        canonical_uuid,expected_version,resultado,target_uuid,evidencia_referencia,politica_versao,completo,ocorrido_em)
    VALUES(@evento,@origem,@versao+1,'RESOLUCAO','REFERENCIA',@destino,@versao,'ASSOCIACAO_EXISTENTE',@destino,
        CONCAT(N'CONFIRMACAO_CADASTRAL:',@confirmacao),N'CPF_VIGENTE_NA_ORIGEM_D',1,@agora);
    INSERT identidade.reancoragem_cpf_origem(evento_id,lote_id,observacao_recebida,confirmacao_vigente,uuid_anterior,uuid_destino)
    VALUES(@evento,@lote,@observacao,@confirmacao,@atual,@destino);
    UPDATE identidade.pessoa_origem_progressiva
       SET estado='REFERENCIA',canonical_uuid=@destino,versao=@versao+1,
           ultimo_destino_externo_uuid=IIF(@destino=@inicial,NULL,@destino),
           ultima_resolucao_em=@agora,atualizado_em=@agora
     WHERE pessoa_origem_id=@origem AND versao=@versao;
    IF @@ROWCOUNT<>1 THROW 52994,'Versao progressiva mudou durante a reancoragem.',1;
    IF @atual<>@destino
    BEGIN
        INSERT identidade.reavaliacao_origem_apos_cpf(evento_id,pessoa_origem_id,entrega_id,uuid_antes,versao_antes)
        SELECT @evento,p.pessoa_origem_id,l.entrega_id,p.canonical_uuid,p.versao
        FROM identidade.pessoa_origem_progressiva p
        CROSS APPLY silver.fn_vigencia_pessoa_cadastral(p.pessoa_origem_id,NULL) vig
        JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=vig.pessoa_observacao_id
        JOIN ingestao.lote l ON l.lote_id=@lote
        WHERE p.pessoa_origem_id<>@origem AND p.estado='REFERENCIA' AND p.canonical_uuid IN (@atual,@destino)
          AND vig.estado='VIGENTE' AND po.cpf IS NULL
          AND NOT EXISTS (SELECT 1 FROM silver.pessoa_observacao obs JOIN identidade.vinculo_fonte v
              ON v.pessoa_observacao_id=obs.pessoa_observacao_id
              WHERE obs.pessoa_origem_id=p.pessoa_origem_id AND v.ativo=1 AND v.metodo_resolucao IN
                  (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'));
    END;
END;
GO
CREATE OR ALTER TRIGGER identidade.tr_vinculo_fonte_progressiva
ON identidade.vinculo_fonte
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @pessoa_origem_id BIGINT;
    DECLARE @canonical_uuid UNIQUEIDENTIFIER;
    DECLARE @versao_resultado BIGINT;
    DECLARE @resultado TABLE(
        initial_uuid UNIQUEIDENTIFIER NOT NULL,
        legacy_pessoa_uuid UNIQUEIDENTIFIER NULL,
        estado VARCHAR(20) NOT NULL,
        versao BIGINT NOT NULL
    );

    DECLARE progressiva_novos CURSOR LOCAL FAST_FORWARD FOR
        SELECT DISTINCT o.pessoa_origem_id
          FROM inserted i
          JOIN silver.pessoa_observacao o
            ON o.pessoa_observacao_id=i.pessoa_observacao_id
          LEFT JOIN identidade.pessoa_origem_progressiva p
            ON p.pessoa_origem_id=o.pessoa_origem_id
         WHERE o.pessoa_origem_id IS NOT NULL
           AND p.pessoa_origem_id IS NULL;

    OPEN progressiva_novos;
    FETCH NEXT FROM progressiva_novos INTO @pessoa_origem_id;
    WHILE @@FETCH_STATUS=0
    BEGIN
        DELETE FROM @resultado;
        INSERT INTO @resultado(initial_uuid,legacy_pessoa_uuid,estado,versao)
            EXEC identidade.sp_assegurar_origem_progressiva @pessoa_origem_id=@pessoa_origem_id;
        FETCH NEXT FROM progressiva_novos INTO @pessoa_origem_id;
    END;
    CLOSE progressiva_novos;
    DEALLOCATE progressiva_novos;

    -- Um mesmo lote não pode publicar dois UUIDs determinísticos para a mesma origem.
    IF EXISTS(
        SELECT o.pessoa_origem_id
          FROM inserted i
          JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=i.pessoa_observacao_id
         WHERE o.pessoa_origem_id IS NOT NULL
           AND i.metodo_resolucao='CPF_DETERMINISTICO' AND i.status='RESOLVIDO' AND i.pessoa_uuid IS NOT NULL
         GROUP BY o.pessoa_origem_id
        HAVING COUNT(DISTINCT i.pessoa_uuid)>1)
        THROW 51132,'Vínculos CPF determinísticos divergentes para a mesma origem na mesma transação.',1;

    DECLARE @observacao bigint,@lote uniqueidentifier,@confirmada bit;
    DECLARE progressiva_referencias CURSOR LOCAL FAST_FORWARD FOR
        SELECT o.pessoa_origem_id,i.pessoa_uuid,o.pessoa_observacao_id,o.lote_id,
               IIF(EXISTS(SELECT 1 FROM silver.pessoa_confirmacao_cadastral c
                    WHERE c.pessoa_observacao_id=o.pessoa_observacao_id AND c.lote_id=o.lote_id),1,0)
        FROM inserted i JOIN silver.pessoa_observacao o ON o.pessoa_observacao_id=i.pessoa_observacao_id
        WHERE o.pessoa_origem_id IS NOT NULL AND i.metodo_resolucao='CPF_DETERMINISTICO'
          AND i.status='RESOLVIDO' AND i.pessoa_uuid IS NOT NULL;

    OPEN progressiva_referencias;
    FETCH NEXT FROM progressiva_referencias INTO @pessoa_origem_id,@canonical_uuid,@observacao,@lote,@confirmada;
    WHILE @@FETCH_STATUS=0
    BEGIN
        SET @versao_resultado=NULL;
        IF @confirmada=1
            EXEC identidade.sp_aplicar_cpf_vigente_origem @pessoa_origem_id,@observacao,@lote;
        ELSE
            EXEC identidade.sp_publicar_referencia_progressiva_deterministica
             @pessoa_origem_id=@pessoa_origem_id,
             @canonical_uuid=@canonical_uuid,
             @evidencia_referencia=N'CPF_ANCORA_DETERMINISTICA',
             @politica_versao=N'CPF_ANCORA_V1',
             @versao_resultado=@versao_resultado OUTPUT;
        FETCH NEXT FROM progressiva_referencias INTO @pessoa_origem_id,@canonical_uuid,@observacao,@lote,@confirmada;
    END;
    CLOSE progressiva_referencias;
    DEALLOCATE progressiva_referencias;
END;
GO
CREATE OR ALTER VIEW identidade.v_calculo_vinculo_corrente AS
WITH individual AS (
SELECT b.vinculo_id,b.pessoa_observacao_id,b.pessoa_uuid,b.metodo_resolucao,b.score,b.status,b.motivo,b.modelo_id,b.linkage_run_id,b.resolvido_em
FROM identidade.vinculo_fonte b
WHERE b.ativo=1 AND (
    b.metodo_resolucao IN(N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')
    OR NOT EXISTS (
        SELECT 1
        FROM identidade.linkage_resultado r WITH (FORCESEEK (IX_identidade_linkage_resultado_corrente (pessoa_observacao_id)))
        JOIN identidade.linkage_run lr ON lr.linkage_run_id=r.linkage_run_id
        WHERE r.pessoa_observacao_id=b.pessoa_observacao_id AND lr.status=N'PUBLICADO'
            AND r.resultado_publicacao IS NOT NULL AND r.status_publicacao IS NOT NULL AND r.publicado_em IS NOT NULL
    )
)
UNION ALL
SELECT CAST(NULL AS BIGINT),r.pessoa_observacao_id,r.pessoa_uuid_publicado,N'LINKAGE_PROBABILISTICO',
       CASE WHEN r.resultado_publicacao=N'ASSOCIACAO_EXISTENTE' AND r.status=N'RESOLVIDO'
                 AND r.pessoa_uuid_resolvido=r.pessoa_uuid_publicado THEN r.score_melhor END,
       r.status_publicacao,r.motivo_publicacao,r.modelo_id,r.linkage_run_id,r.publicado_em
FROM identidade.linkage_resultado r
-- A chave única (run, observação) identifica a linha corrente. Ao buscar por pessoa,
-- o índice de destino encontra linhas candidatas. A publicação vencedora de cada
-- observação é escolhida entre todos os destinos, inclusive conflitos e abstenções.
WHERE r.linkage_run_id=(
    SELECT TOP (1) history.linkage_run_id
    FROM identidade.linkage_resultado history WITH (FORCESEEK (IX_identidade_linkage_resultado_corrente (pessoa_observacao_id)))
    JOIN identidade.linkage_run lr ON lr.linkage_run_id=history.linkage_run_id
    WHERE history.pessoa_observacao_id=r.pessoa_observacao_id AND lr.status=N'PUBLICADO'
      AND history.resultado_publicacao IS NOT NULL AND history.status_publicacao IS NOT NULL AND history.publicado_em IS NOT NULL
    ORDER BY lr.publicado_em DESC,lr.iniciado_em DESC,lr.linkage_run_id DESC
) AND NOT EXISTS (
    SELECT 1 FROM identidade.vinculo_fonte b
    WHERE b.pessoa_observacao_id=r.pessoa_observacao_id AND b.ativo=1 AND
      b.metodo_resolucao IN(N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO')
)
)
SELECT i.vinculo_id,i.pessoa_observacao_id,COALESCE(ref.canonical_uuid,i.pessoa_uuid) pessoa_uuid,
       CASE WHEN ref.canonical_uuid IS NULL THEN i.metodo_resolucao ELSE N'PROPAGACAO_NA_ORIGEM' END metodo_resolucao,
       CASE WHEN ref.canonical_uuid IS NULL THEN i.score END score,
       CASE WHEN ref.canonical_uuid IS NULL THEN i.status ELSE N'RESOLVIDO' END status,
       CASE WHEN ref.canonical_uuid IS NULL THEN i.motivo ELSE N'REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM' END motivo,
       CASE WHEN ref.canonical_uuid IS NULL THEN i.modelo_id ELSE ref.modelo_id END modelo_id,
       CASE WHEN ref.canonical_uuid IS NULL THEN i.linkage_run_id ELSE ref.linkage_run_id END linkage_run_id,
       COALESCE(ref.ocorrido_em,i.resolvido_em) resolvido_em
FROM individual i
OUTER APPLY (
    SELECT e.canonical_uuid,e.ocorrido_em,e.linkage_run_id,r.modelo_id
    FROM silver.pessoa_observacao po JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=po.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva_evento e ON e.pessoa_origem_id=p.pessoa_origem_id AND e.versao=p.versao
    LEFT JOIN identidade.linkage_run r ON r.linkage_run_id=e.linkage_run_id
    WHERE po.pessoa_observacao_id=i.pessoa_observacao_id AND p.estado='REFERENCIA'
      AND e.estado='REFERENCIA' AND e.canonical_uuid=p.canonical_uuid AND e.completo=1
      AND (e.linkage_run_id IS NULL OR r.status='PUBLICADO')
      AND ((i.status IN (N'NAO_RESOLVIDO',N'CONFLITO') AND i.pessoa_uuid IS NULL
          AND i.metodo_resolucao IN (N'PENDENTE_PROBABILISTICO',N'LINKAGE_PROBABILISTICO'))
           OR (e.politica_versao IN(N'CPF_VIGENTE_NA_ORIGEM_D',N'REAVALIACAO_APOS_CPF_D')
               AND (i.pessoa_uuid IS NULL OR i.pessoa_uuid<>e.canonical_uuid)))
) ref;
GO
CREATE OR ALTER TRIGGER identidade.tr_progressiva_projetar_fatos_historicos
ON identidade.pessoa_origem_progressiva AFTER UPDATE AS
BEGIN
    SET NOCOUNT ON;
    IF NOT UPDATE(canonical_uuid) RETURN;
    SELECT ro.registro_observacao_id,vc.pessoa_uuid INTO #fatos_pendentes_origem
    FROM inserted i JOIN deleted d ON d.pessoa_origem_id=i.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva_evento e ON e.pessoa_origem_id=i.pessoa_origem_id AND e.versao=i.versao
    JOIN silver.pessoa_observacao po ON po.pessoa_origem_id=i.pessoa_origem_id
    JOIN silver.registro_observacao ro ON ro.pessoa_observacao_id=po.pessoa_observacao_id
    JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
    WHERE i.estado='REFERENCIA' AND (d.canonical_uuid IS NULL OR d.canonical_uuid<>i.canonical_uuid)
      AND e.linkage_run_id IS NULL
      AND (vc.metodo_resolucao=N'PROPAGACAO_NA_ORIGEM' OR e.politica_versao=N'CPF_VIGENTE_NA_ORIGEM_D')
      AND vc.pessoa_uuid=i.canonical_uuid;
    IF @@ROWCOUNT=0 RETURN;
    CREATE UNIQUE CLUSTERED INDEX ix_fatos_pendentes_origem ON #fatos_pendentes_origem(registro_observacao_id);

    UPDATE f SET pessoa_uuid=p.pessoa_uuid,estado_atribuicao_identidade='ATRIBUIDA',atualizado_em=SYSDATETIMEOFFSET()
    FROM gold.beneficio_concedido f JOIN #fatos_pendentes_origem p ON p.registro_observacao_id=f.registro_observacao_id
    WHERE f.pessoa_uuid IS NULL OR f.pessoa_uuid<>p.pessoa_uuid;
    UPDATE f SET pessoa_uuid=p.pessoa_uuid,estado_atribuicao_identidade='ATRIBUIDA',atualizado_em=SYSDATETIMEOFFSET()
    FROM gold.servico_prestado f JOIN #fatos_pendentes_origem p ON p.registro_observacao_id=f.registro_observacao_id
    WHERE f.pessoa_uuid IS NULL OR f.pessoa_uuid<>p.pessoa_uuid;
    UPDATE f SET pessoa_uuid=p.pessoa_uuid,estado_atribuicao_identidade='ATRIBUIDA',atualizado_em=SYSDATETIMEOFFSET()
    FROM serving.registro_integrado f JOIN #fatos_pendentes_origem p ON p.registro_observacao_id=f.registro_observacao_id
    WHERE f.pessoa_uuid IS NULL OR f.pessoa_uuid<>p.pessoa_uuid;
END;
GO

-- A projeção vigente já inclui as observações históricas cuja origem mudou de CPF.
CREATE OR ALTER FUNCTION identidade.fn_observacoes_resolvidas_por_uuid(@pessoa_uuid uniqueidentifier)
RETURNS TABLE AS RETURN (
    SELECT pessoa_observacao_id FROM identidade.v_vinculo_corrente
    WHERE pessoa_uuid=@pessoa_uuid AND status='RESOLVIDO'
);
GO
CREATE OR ALTER TRIGGER identidade.tr_reancoragem_cpf_origem_imutavel
ON identidade.reancoragem_cpf_origem INSTEAD OF UPDATE,DELETE AS
    THROW 52988,'O historico da reancoragem por CPF e imutavel.',1;
GO
CREATE OR ALTER TRIGGER identidade.tr_reavaliacao_origem_apos_cpf_imutavel
ON identidade.reavaliacao_origem_apos_cpf INSTEAD OF UPDATE,DELETE AS
    THROW 52988,'O historico da reancoragem por CPF e imutavel.',1;
GO
CREATE OR ALTER TRIGGER identidade.tr_reavaliacao_cpf_run_imutavel
ON identidade.reavaliacao_cpf_run INSTEAD OF UPDATE,DELETE AS
    THROW 52988,'O historico da reancoragem por CPF e imutavel.',1;
GO
-- Publicar somente uma decisão do modelo congelado para o representante A7
-- capturado por causa de uma reancoragem. DT-10 verá a nova versão e gravará
-- seu recibo imutável na mesma transação.
CREATE OR ALTER PROCEDURE identidade.sp_publicar_reavaliacao_cpf
    @run uniqueidentifier,@modelo uniqueidentifier,@limiar decimal(19,12),@margem decimal(19,12)
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT EXISTS(SELECT 1 FROM identidade.reavaliacao_cpf_run WHERE linkage_run_id=@run) RETURN;
    IF @@TRANCOUNT=0 OR NOT EXISTS(SELECT 1 FROM identidade.linkage_run
        WHERE linkage_run_id=@run AND modelo_versao=9 AND modelo_id=@modelo AND tipo_run='INCREMENTAL'
          AND solicitado_por='V9_DEV_QUEUE' AND status='EXECUTANDO')
        THROW 52994,'Reavaliacao sem publicacao incremental correspondente.',1;

    -- Conferir toda a seleção congelada, inclusive as abstenções. Uma situação
    -- obsoleta ou um resultado ausente não pode produzir um recibo de conservação.
    IF EXISTS (
        SELECT 1 FROM identidade.reavaliacao_cpf_run t
        JOIN identidade.reavaliacao_origem_apos_cpf a ON a.evento_id=t.evento_id AND a.pessoa_origem_id=t.pessoa_origem_id
        JOIN identidade.pessoa_origem_progressiva p WITH(UPDLOCK,HOLDLOCK) ON p.pessoa_origem_id=t.pessoa_origem_id
        LEFT JOIN identidade.fn_vigencia_publicacao_linkage(@run) v ON v.pessoa_origem_id=t.pessoa_origem_id
        LEFT JOIN identidade.linkage_resultado r ON r.linkage_run_id=@run AND r.pessoa_observacao_id=t.observacao_vigente
        WHERE t.linkage_run_id=@run AND (
            r.linkage_resultado_id IS NULL OR r.modelo_id<>@modelo OR v.estado IS NULL OR v.estado<>'VIGENTE_NO_RUN'
            OR v.representante_observacao_id IS NULL OR v.representante_observacao_id<>t.observacao_vigente
            OR (r.status='RESOLVIDO' AND NOT EXISTS(SELECT 1 FROM gold.pessoa g
                    WHERE g.pessoa_uuid=r.pessoa_uuid_resolvido AND g.estado_identidade='REFERENCIA'))
            OR p.estado<>'REFERENCIA' OR NOT (
                (p.versao=a.versao_antes AND p.canonical_uuid=a.uuid_antes)
                OR EXISTS(SELECT 1 FROM identidade.pessoa_origem_progressiva_evento e
                    WHERE e.linkage_run_id=@run AND e.pessoa_origem_id=p.pessoa_origem_id AND e.versao=p.versao
                      AND e.expected_version=a.versao_antes AND e.canonical_uuid=p.canonical_uuid
                      AND e.canonical_uuid=r.pessoa_uuid_resolvido AND e.politica_versao=N'REAVALIACAO_APOS_CPF_D'))
            OR EXISTS(SELECT 1 FROM silver.pessoa_observacao o JOIN identidade.vinculo_fonte f
                ON f.pessoa_observacao_id=o.pessoa_observacao_id WHERE o.pessoa_origem_id=t.pessoa_origem_id
                AND f.ativo=1 AND f.metodo_resolucao IN(N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                                                       N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'))
        ))
        THROW 52994,'Reavaliacao congelada sem resultado valido ou com referencia alterada.',1;

    -- O resultado original do scorer já incorporou as guardas do modelo, antes
    -- do arredondamento no ledger. Um recibo persistido contraditório não autoriza a mudança.
    IF @limiar IS NULL OR @limiar<=0 OR @limiar>1 OR @margem IS NULL OR @margem<0 OR EXISTS(
        SELECT 1 FROM identidade.reavaliacao_cpf_run t JOIN identidade.linkage_resultado r
            ON r.linkage_run_id=t.linkage_run_id AND r.pessoa_observacao_id=t.observacao_vigente
        WHERE t.linkage_run_id=@run AND r.status='RESOLVIDO' AND (
            r.modelo_id<>@modelo OR r.pessoa_uuid_resolvido IS NULL OR r.melhor_candidato_uuid IS NULL
            OR r.pessoa_uuid_resolvido<>r.melhor_candidato_uuid OR r.score_melhor IS NULL OR r.score_melhor<@limiar
            OR (r.segundo_candidato_uuid IS NOT NULL AND (r.margem IS NULL OR r.margem<@margem))))
        THROW 52994,'Resultado de reavaliacao contradiz o modelo fixado.',1;

    SELECT DISTINCT a.pessoa_origem_id,a.versao_antes,a.uuid_antes,t.observacao_vigente,
           r.pessoa_uuid_resolvido destino,r.modelo_id
    INTO #mudancas_cpf
    FROM identidade.reavaliacao_cpf_run t
    JOIN identidade.reavaliacao_origem_apos_cpf a ON a.evento_id=t.evento_id AND a.pessoa_origem_id=t.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva p WITH(UPDLOCK,HOLDLOCK) ON p.pessoa_origem_id=t.pessoa_origem_id
    JOIN identidade.fn_vigencia_publicacao_linkage(@run) v ON v.pessoa_origem_id=t.pessoa_origem_id
        AND v.estado='VIGENTE_NO_RUN' AND v.representante_observacao_id=t.observacao_vigente
    JOIN identidade.linkage_resultado r ON r.linkage_run_id=@run AND r.pessoa_observacao_id=t.observacao_vigente
    JOIN identidade.linkage_run lr ON lr.linkage_run_id=@run AND lr.modelo_id=r.modelo_id AND lr.correlation_id=a.entrega_id
    JOIN gold.pessoa g ON g.pessoa_uuid=r.pessoa_uuid_resolvido AND g.estado_identidade='REFERENCIA'
    WHERE t.linkage_run_id=@run AND p.estado='REFERENCIA' AND p.versao=a.versao_antes AND p.canonical_uuid=a.uuid_antes
      AND r.status='RESOLVIDO' AND r.pessoa_uuid_resolvido=r.melhor_candidato_uuid AND r.score_melhor IS NOT NULL
      AND r.pessoa_uuid_resolvido<>a.uuid_antes
      AND NOT EXISTS(SELECT 1 FROM silver.pessoa_observacao obs JOIN identidade.vinculo_fonte f
          ON f.pessoa_observacao_id=obs.pessoa_observacao_id
          WHERE obs.pessoa_origem_id=t.pessoa_origem_id AND f.ativo=1 AND f.metodo_resolucao IN
              (N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'));
    IF NOT EXISTS(SELECT 1 FROM #mudancas_cpf) RETURN;
    CREATE UNIQUE CLUSTERED INDEX ix_mudancas_cpf ON #mudancas_cpf(pessoa_origem_id);
    DECLARE @id uniqueidentifier,@lock int,@nome nvarchar(255);
    DECLARE refs CURSOR LOCAL FAST_FORWARD FOR
        SELECT uuid_antes FROM #mudancas_cpf UNION SELECT destino FROM #mudancas_cpf ORDER BY 1;
    OPEN refs;
    FETCH NEXT FROM refs INTO @id;
    WHILE @@FETCH_STATUS=0
    BEGIN
        SET @nome=N'JORNADA:COMPOSICAO:REF:'+LOWER(CONVERT(nvarchar(36),@id));
        EXEC @lock=sys.sp_getapplock @Resource=@nome,@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=30000;
        IF @lock<0 THROW 51817,'Falha ao serializar referencias da reavaliacao.',1;
        FETCH NEXT FROM refs INTO @id;
    END;
    CLOSE refs;
    DEALLOCATE refs;
    DECLARE @agora datetimeoffset(7)=TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00');
    INSERT identidade.pessoa_origem_progressiva_evento(evento_id,pessoa_origem_id,versao,tipo,estado,canonical_uuid,
        expected_version,resultado,target_uuid,evidencia_referencia,politica_versao,modelo_versao,universo_referencia,
        completo,ocorrido_em,linkage_run_id)
    SELECT NEWID(),pessoa_origem_id,versao_antes+1,'RESOLUCAO','REFERENCIA',destino,versao_antes,'ASSOCIACAO_EXISTENTE',
        destino,CONCAT(N'LINKAGE_RUN:',@run,N':OBS:',observacao_vigente),N'REAVALIACAO_APOS_CPF_D',
        CONCAT(N'LINKAGE:',modelo_id,N':V9'),CONCAT(N'LINKAGE_RUN:',@run),1,@agora,@run
    FROM #mudancas_cpf;
    UPDATE p SET canonical_uuid=m.destino,versao=m.versao_antes+1,
        ultimo_destino_externo_uuid=IIF(p.initial_uuid=m.destino,NULL,m.destino),
        ultima_resolucao_em=@agora,atualizado_em=@agora
    FROM identidade.pessoa_origem_progressiva p JOIN #mudancas_cpf m ON p.pessoa_origem_id=m.pessoa_origem_id;
END;
GO
-- Uma linha por origem e run publicado, mesmo quando dois eventos a selecionaram.
CREATE OR ALTER VIEW identidade.v_desfecho_reavaliacao_cpf AS
WITH origens AS (
    SELECT DISTINCT t.linkage_run_id,t.pessoa_origem_id,t.observacao_vigente,a.uuid_antes
    FROM identidade.reavaliacao_cpf_run t JOIN identidade.reavaliacao_origem_apos_cpf a
        ON a.evento_id=t.evento_id AND a.pessoa_origem_id=t.pessoa_origem_id
)
SELECT o.linkage_run_id,o.pessoa_origem_id,r.status status_decisao,r.motivo,
       CASE WHEN r.status='RESOLVIDO' AND r.pessoa_uuid_resolvido IS NOT NULL
            AND NOT EXISTS(SELECT 1 FROM identidade.reavaliacao_cpf_run t
                JOIN identidade.reancoragem_cpf_origem e ON e.evento_id=t.evento_id
                WHERE t.linkage_run_id=o.linkage_run_id AND t.pessoa_origem_id=o.pessoa_origem_id
                AND r.pessoa_uuid_resolvido IN(e.uuid_anterior,e.uuid_destino))
            THEN 1 ELSE 0 END terceiro_vencedor,
       CASE WHEN r.status IN ('NAO_RESOLVIDO','CONFLITO') AND r.motivo IS NOT NULL
                AND r.pessoa_uuid_resolvido IS NULL AND r.pessoa_uuid_publicado=o.uuid_antes THEN 'ABSTENCAO'
            WHEN r.status='RESOLVIDO' AND r.pessoa_uuid_resolvido=o.uuid_antes
                AND r.pessoa_uuid_publicado=o.uuid_antes THEN 'CONSERVACAO'
            WHEN r.status='RESOLVIDO' AND r.pessoa_uuid_resolvido<>o.uuid_antes
                AND r.pessoa_uuid_publicado=r.pessoa_uuid_resolvido
                AND EXISTS (SELECT 1 FROM identidade.pessoa_origem_progressiva_evento e
                    WHERE e.linkage_run_id=o.linkage_run_id AND e.pessoa_origem_id=o.pessoa_origem_id
                      AND e.canonical_uuid=r.pessoa_uuid_publicado AND e.politica_versao=N'REAVALIACAO_APOS_CPF_D')
                THEN 'TRANSFERENCIA' ELSE 'INCONSISTENTE' END desfecho
FROM origens o JOIN identidade.linkage_run l ON l.linkage_run_id=o.linkage_run_id AND l.status='PUBLICADO'
LEFT JOIN identidade.linkage_resultado r ON r.linkage_run_id=o.linkage_run_id AND r.pessoa_observacao_id=o.observacao_vigente;
GO
-- A publicação usa este conjunto temporário para recompor o Gold em lote.
CREATE OR ALTER PROCEDURE identidade.sp_incluir_referencias_anteriores_cpf @run_id uniqueidentifier
AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS(SELECT 1 FROM identidade.reavaliacao_cpf_run WHERE linkage_run_id=@run_id)
       AND EXISTS(SELECT 1 FROM identidade.v_desfecho_reavaliacao_cpf
                  WHERE linkage_run_id=@run_id AND desfecho='INCONSISTENTE')
        THROW 52994,'A publicacao da reavaliacao diverge da decisao e do historico.',1;
    INSERT #gold_progressiva(pessoa_uuid)
    SELECT DISTINCT a.uuid_antes
    FROM identidade.reavaliacao_cpf_run t JOIN identidade.reavaliacao_origem_apos_cpf a
        ON a.evento_id=t.evento_id AND a.pessoa_origem_id=t.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva_evento e ON e.linkage_run_id=t.linkage_run_id
        AND e.pessoa_origem_id=t.pessoa_origem_id AND e.politica_versao=N'REAVALIACAO_APOS_CPF_D'
    WHERE t.linkage_run_id=@run_id AND NOT EXISTS
        (SELECT 1 FROM #gold_progressiva g WHERE g.pessoa_uuid=a.uuid_antes);
END;
GO
CREATE OR ALTER PROCEDURE identidade.sp_verificar_reancoragem_cpf @ocorreu bit OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @ocorreu=IIF(EXISTS(SELECT 1 FROM identidade.reancoragem_cpf_origem),1,0);
END;
GO
-- Reaplicar o manifesto também reaplica o cálculo anterior da classe A.
-- Restaurar as projeções das origens que já têm eventos de classe D.
DECLARE @historicas identidade.ObservacoesVinculo;
INSERT @historicas(pessoa_observacao_id)
SELECT po.pessoa_observacao_id FROM silver.pessoa_observacao po
JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=po.pessoa_origem_id
JOIN identidade.pessoa_origem_progressiva_evento e ON e.pessoa_origem_id=p.pessoa_origem_id AND e.versao=p.versao
WHERE e.politica_versao IN(N'CPF_VIGENTE_NA_ORIGEM_D',N'REAVALIACAO_APOS_CPF_D');
EXEC identidade.sp_atualizar_vinculo_vigente @historicas;
COMMIT TRANSACTION;
GO
