-- Publicação incremental canônica, instalada pelo manifesto 3.70.
-- Publicação D4 a partir da confirmação durável da origem no corte.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET XACT_ABORT ON;
SET NOCOUNT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sys.sp_getapplock @Resource=N'Jornada.Linkage.Runner.Publish',
    @LockMode=N'Exclusive',@LockOwner=N'Transaction',@LockTimeout=60000;
IF @lock<0 THROW 52991,'Publication migration lock unavailable.',1;
-- Dependências estruturais do manifesto, inclusive o índice usado no FORCESEEK.
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'identidade.linkage_resultado')
               AND name=N'IX_identidade_linkage_resultado_corrente' AND is_disabled=0)
    OR OBJECT_ID(N'identidade.fn_observacoes_resolvidas_por_uuid',N'IF') IS NULL
    OR OBJECT_ID(N'identidade.fn_vigencia_publicacao_linkage',N'IF') IS NULL
    THROW 52993,'Incremental publication prerequisites missing.',1;
GO
CREATE OR ALTER VIEW identidade.v_vinculo_corrente AS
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
      AND i.status IN (N'NAO_RESOLVIDO',N'CONFLITO') AND i.pessoa_uuid IS NULL
      AND i.metodo_resolucao IN (N'PENDENTE_PROBABILISTICO',N'LINKAGE_PROBABILISTICO')
) ref;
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

    UNION ALL
    -- Existing resolved links use the indexed paths above. Only a formerly
    -- unresolved observation can enter via the published origin ledger.
    SELECT po.pessoa_observacao_id
    FROM identidade.pessoa_origem_progressiva p
    JOIN silver.pessoa_observacao po ON po.pessoa_origem_id=p.pessoa_origem_id
    JOIN identidade.v_vinculo_corrente vc ON vc.pessoa_observacao_id=po.pessoa_observacao_id
    WHERE p.estado='REFERENCIA' AND p.canonical_uuid=@pessoa_uuid
      AND vc.pessoa_uuid=@pessoa_uuid AND vc.metodo_resolucao=N'PROPAGACAO_NA_ORIGEM'
);
GO

-- Um CPF tardio pode estabelecer a referência no Processor, entre dois runs.
-- As movimentações permanecem ligadas à observação que foi recebida com elas.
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
      AND e.linkage_run_id IS NULL AND vc.metodo_resolucao=N'PROPAGACAO_NA_ORIGEM'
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

CREATE OR ALTER PROCEDURE identidade.sp_publicar_resolucao_progressiva_linkage_lote
    @linkage_run_id UNIQUEIDENTIFIER,
    @observacao_escalar BIGINT=NULL
AS
BEGIN
    SET NOCOUNT ON;
    SET XACT_ABORT ON;

    IF @@TRANCOUNT = 0
        THROW 51801, 'DT-10: publicação progressiva em lote exige transação explícita.', 1;

    DECLARE @isolation SMALLINT;
    SELECT @isolation = transaction_isolation_level
    FROM sys.dm_exec_sessions
    WHERE session_id = @@SPID;
    IF @isolation <> 4
        THROW 51825, 'DT-10: publicação em lote exige isolamento SERIALIZABLE.', 1;

    -- O mesmo lock do runner serializa a publicação quando a procedure é chamada
    -- diretamente por integrações e impede a interposição de dois runs.
    DECLARE @publication_lock INT;
    EXEC @publication_lock = sys.sp_getapplock
        @Resource=N'Jornada.Linkage.Runner.Publish',
        @LockMode=N'Exclusive',
        @LockOwner=N'Transaction',
        @LockTimeout=60000;
    IF @publication_lock < 0
        THROW 51826, 'DT-10: não foi possível serializar o run.', 1;

    DECLARE @status NVARCHAR(30), @avaliados BIGINT, @elegiveis BIGINT,
            @itens BIGINT, @resultados BIGINT;
    SELECT @status=status, @avaliados=avaliados, @elegiveis=registros_elegiveis
    FROM identidade.linkage_run WITH(UPDLOCK,HOLDLOCK)
    WHERE linkage_run_id=@linkage_run_id;

    IF @status IS NULL OR @status<>N'EXECUTANDO'
        THROW 51803, 'DT-10: somente run EXECUTANDO pode publicar.', 1;

    SELECT @itens=COUNT_BIG(*)
    FROM identidade.linkage_run_item WITH(HOLDLOCK)
    WHERE linkage_run_id=@linkage_run_id;

    SELECT @resultados=COUNT_BIG(*)
    FROM identidade.linkage_resultado WITH(UPDLOCK,HOLDLOCK)
    WHERE linkage_run_id=@linkage_run_id;

    IF @avaliados<>@elegiveis OR @itens<>@elegiveis OR @resultados<>@elegiveis
        THROW 51818, 'DT-10: run incompleto não pode publicar identidade progressiva.', 1;

    IF EXISTS(
        SELECT 1 FROM identidade.linkage_resultado r WITH(HOLDLOCK)
        WHERE r.linkage_run_id=@linkage_run_id
          AND NOT EXISTS(
              SELECT 1 FROM identidade.linkage_run_item i WITH(HOLDLOCK)
              WHERE i.linkage_run_id=r.linkage_run_id
                AND i.pessoa_observacao_id=r.pessoa_observacao_id))
        OR EXISTS(
        SELECT 1 FROM identidade.linkage_run_item i WITH(HOLDLOCK)
        WHERE i.linkage_run_id=@linkage_run_id
          AND NOT EXISTS(
              SELECT 1 FROM identidade.linkage_resultado r WITH(HOLDLOCK)
              WHERE r.linkage_run_id=i.linkage_run_id
                AND r.pessoa_observacao_id=i.pessoa_observacao_id))
        THROW 51820, 'DT-10: universo do run divergente da evidência materializada.', 1;

    DECLARE @origem_escalar bigint;
    IF @observacao_escalar IS NOT NULL
    BEGIN
        SELECT @origem_escalar=p.pessoa_origem_id
        FROM identidade.linkage_run_item i JOIN silver.pessoa_observacao p ON p.pessoa_observacao_id=i.pessoa_observacao_id
        WHERE i.linkage_run_id=@linkage_run_id AND i.pessoa_observacao_id=@observacao_escalar;
        IF @origem_escalar IS NULL THROW 51804,'DT-10: observacao escalar sem origem no run.',1;
    END;

    -- Snapshot estável dos resultados e precedência determinística/governada.
    -- MAX(protegido) por origem abaixo impede publicar um irmão probabilístico
    -- quando QUALQUER observação da mesma origem tem precedência.
    SELECT r.linkage_resultado_id, r.pessoa_observacao_id, po.pessoa_origem_id,
           po.versao_interna, r.resultado_publicacao, r.pessoa_uuid_publicado,
           r.status_publicacao, r.motivo_publicacao, r.politica_publicacao_versao,
           r.universo_referencia, r.status AS raw_status, r.motivo AS raw_motivo,
           r.modelo_id, r.modelo_versao,
           CASE WHEN EXISTS(
               SELECT 1 FROM identidade.vinculo_fonte vf WITH(HOLDLOCK)
               WHERE vf.pessoa_observacao_id=r.pessoa_observacao_id AND vf.ativo=1
                 AND vf.metodo_resolucao IN(
                     N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                     N'CORRECAO_GOVERNADA',N'CONFLITO_GOVERNADO'))
               THEN 1 ELSE 0 END AS protegido
    INTO #dt10_rows
    FROM identidade.linkage_resultado r WITH(UPDLOCK,HOLDLOCK)
    JOIN silver.pessoa_observacao po WITH(HOLDLOCK)
      ON po.pessoa_observacao_id=r.pessoa_observacao_id
    WHERE r.linkage_run_id=@linkage_run_id AND (@observacao_escalar IS NULL OR po.pessoa_origem_id=@origem_escalar);

    IF EXISTS(
        SELECT 1 FROM #dt10_rows x
        WHERE x.pessoa_origem_id IS NOT NULL
          AND NOT EXISTS(
              SELECT 1 FROM identidade.pessoa_origem_progressiva p WITH(HOLDLOCK)
              WHERE p.pessoa_origem_id=x.pessoa_origem_id))
        THROW 51819, 'DT-10: origem persistente sem initial_uuid.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_rows x
        JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=x.linkage_resultado_id
        WHERE x.raw_motivo LIKE N'SEM[_]CANDIDATO[_]%'
          AND (r.melhor_candidato_uuid IS NOT NULL OR r.segundo_candidato_uuid IS NOT NULL
               OR r.pessoa_uuid_resolvido IS NOT NULL))
        THROW 51835, 'DT-10: ausencia literal contradiz a propria observacao.',1;

    -- Uma decisão direta antiga que já foi aplicada não se recalcula no retry.
    DELETE x FROM #dt10_rows x JOIN identidade.linkage_run_decisao_origem d
      ON d.linkage_run_id=@linkage_run_id AND d.pessoa_origem_id=x.pessoa_origem_id;

    -- A7 já fixou a observação vigente antes do score.
    SELECT o.pessoa_origem_id,COALESCE(a.estado,'EVIDENCIA_INCOMPLETA') AS estado,
           a.representante_observacao_id
    INTO #vigencia
    FROM (SELECT DISTINCT pessoa_origem_id FROM #dt10_rows WHERE pessoa_origem_id IS NOT NULL) o
    LEFT JOIN identidade.fn_vigencia_publicacao_linkage(@linkage_run_id) a ON a.pessoa_origem_id=o.pessoa_origem_id
    OPTION (HASH JOIN, RECOMPILE);

    -- Um corte somente histórico não emite evento de decisão para a origem.
    -- Guardar a referência do ledger, quando existente, sem votar sobre o score histórico.
    UPDATE r SET progressiva_versao=p.versao,
        resultado_publicacao=IIF(p.estado='REFERENCIA',N'ASSOCIACAO_EXISTENTE',N'INDEFINIDA'),
        pessoa_uuid_publicado=IIF(p.estado='REFERENCIA',p.canonical_uuid,NULL),
        status_publicacao=IIF(p.estado='REFERENCIA',N'RESOLVIDO',IIF(x.raw_status='CONFLITO',N'CONFLITO',N'NAO_RESOLVIDO')),
        motivo_publicacao=IIF(p.estado='REFERENCIA',N'REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM',N'SEM_PROPOSTA_VIGENTE')
    FROM #dt10_rows x JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva p WITH(UPDLOCK,HOLDLOCK) ON p.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=x.linkage_resultado_id
    WHERE v.estado='SEM_PROPOSTA_VIGENTE' AND x.protegido=0;

    INSERT identidade.linkage_run_decisao_origem(linkage_run_id,pessoa_origem_id,estado,representante_observacao_id,progressiva_versao)
    SELECT @linkage_run_id,v.pessoa_origem_id,v.estado,v.representante_observacao_id,p.versao
    FROM #vigencia v JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=v.pessoa_origem_id
    WHERE v.estado='SEM_PROPOSTA_VIGENTE';

    ;WITH propostas AS (
        SELECT x.*,MAX(x.protegido) OVER(PARTITION BY x.pessoa_origem_id) AS origem_protegida
        FROM #dt10_rows x WHERE x.pessoa_origem_id IS NOT NULL
    )
    SELECT x.pessoa_origem_id, x.pessoa_observacao_id AS leader_observacao_id,
           x.resultado_publicacao, x.pessoa_uuid_publicado, x.status_publicacao,
           x.motivo_publicacao, x.politica_publicacao_versao, x.universo_referencia,
           x.raw_status, x.raw_motivo, x.modelo_id, x.modelo_versao,
           p.initial_uuid, p.canonical_uuid AS current_uuid, p.estado AS current_state,
           p.versao AS current_version, p.ultimo_destino_externo_uuid,
           e.versao AS replay_version,
           CASE WHEN e.versao IS NOT NULL
                 OR (x.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                     AND p.estado=N'REFERENCIA' AND p.canonical_uuid=x.pessoa_uuid_publicado)
                 OR (x.resultado_publicacao=N'NOVA_IDENTIDADE'
                     AND p.estado=N'REFERENCIA' AND p.canonical_uuid=p.initial_uuid)
                 OR (x.resultado_publicacao=N'INDEFINIDA' AND p.estado=N'INDEFINIDA')
                THEN 0 ELSE 1 END AS needs_event
    INTO #dt10_leaders
    FROM propostas x
    JOIN identidade.pessoa_origem_progressiva p WITH(UPDLOCK,HOLDLOCK)
      ON p.pessoa_origem_id=x.pessoa_origem_id
    LEFT JOIN identidade.pessoa_origem_progressiva_evento e WITH(HOLDLOCK)
      ON e.pessoa_origem_id=x.pessoa_origem_id
     AND e.linkage_run_id=@linkage_run_id
    JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    WHERE x.origem_protegida=0 AND v.estado<>'SEM_PROPOSTA_VIGENTE'
      AND (v.estado<>'VIGENTE_NO_RUN' OR x.pessoa_observacao_id=v.representante_observacao_id);

    -- Mesmos guardas da procedure escalar, aplicados a TODAS as origens antes
    -- de escrever o primeiro evento. Replay do mesmo run retém a versão já emitida.
    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.resultado_publicacao IS NULL
           OR l.politica_publicacao_versao IS NULL
           OR LTRIM(RTRIM(l.politica_publicacao_versao))=N'')
        THROW 51805, 'DT-10: política/decisão de publicação ausente.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL
          AND l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
          AND (l.status_publicacao<>N'RESOLVIDO' OR l.pessoa_uuid_publicado IS NULL))
        THROW 51806, 'DT-10: associação exige UUID e status RESOLVIDO.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
          AND l.current_state=N'REFERENCIA'
          AND (l.current_uuid<>l.pessoa_uuid_publicado OR l.current_uuid IS NULL))
        THROW 51807, 'DT-10: linkage não pode trocar referência já estabelecida.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.needs_event=1 AND l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
          AND NOT EXISTS(
              SELECT 1 FROM identidade.cpf_ancora a WITH(HOLDLOCK)
              WHERE a.pessoa_uuid=l.pessoa_uuid_publicado)
          AND NOT EXISTS(
              SELECT 1 FROM identidade.pessoa_origem_progressiva p WITH(HOLDLOCK)
              WHERE p.pessoa_origem_id<>l.pessoa_origem_id AND p.estado=N'REFERENCIA'
                AND p.canonical_uuid=l.pessoa_uuid_publicado)
          AND NOT EXISTS(
              SELECT 1 FROM identidade.vinculo_fonte vf WITH(HOLDLOCK)
              WHERE vf.ativo=1 AND vf.status=N'RESOLVIDO'
                AND vf.pessoa_uuid=l.pessoa_uuid_publicado
                AND vf.metodo_resolucao IN(
                    N'CPF_DETERMINISTICO',N'UUID_JORNADA_RETROALIMENTACAO',
                    N'CORRECAO_GOVERNADA')))
        THROW 51808, 'DT-10: destino probabilístico não é referência estabelecida.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND (l.status_publicacao<>N'RESOLVIDO'
               OR l.pessoa_uuid_publicado IS NULL
               OR l.pessoa_uuid_publicado<>l.initial_uuid))
        THROW 51809, 'DT-10: NOVA_IDENTIDADE somente promove o initial_uuid da origem.', 1;

    -- DT-10 V9: the lower nonmatch is NOT equivalent to no candidates.
    -- No operational producer emits this reason until a separate DT-15 gate.
    -- An explicit, versioned, content-addressed policy must authorize EACH
    -- leader; any mismatch aborts before the first ledger write.
    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.raw_motivo=N'LIMIAR_INFERIOR_V9_GOVERNADO')
    BEGIN
        IF EXISTS(
            SELECT 1 FROM #dt10_leaders l
            LEFT JOIN identidade.v9_dt10_lower_policy p WITH(UPDLOCK,HOLDLOCK)
              ON p.politica_versao=l.politica_publicacao_versao AND p.habilitada=1
            LEFT JOIN identidade.modelo_linkage m WITH(HOLDLOCK)
              ON m.modelo_id=p.modelo_id
            LEFT JOIN auditoria.modelo_linkage_aprovacao a WITH(HOLDLOCK)
              ON a.aprovacao_id=p.aprovacao_id
            -- The lower band is a claim about the SAME raw Rank/Resolve
            -- observation. Never trust the proposed publication reason alone:
            -- the strongest candidate and posterior must really be persisted.
            LEFT JOIN identidade.linkage_resultado r WITH(HOLDLOCK)
              ON r.linkage_run_id=@linkage_run_id
             AND r.pessoa_observacao_id=l.leader_observacao_id
            WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
              AND l.raw_motivo=N'LIMIAR_INFERIOR_V9_GOVERNADO'
              AND (r.linkage_resultado_id IS NULL
                   OR r.status<>N'NAO_RESOLVIDO'
                   OR r.melhor_candidato_uuid IS NULL
                   OR r.score_melhor IS NULL
                   OR r.score_melhor>=p.limiar_inferior
                   OR p.politica_versao IS NULL
                   OR p.modelo_id<>l.modelo_id OR p.modelo_versao<>l.modelo_versao
                   OR m.modelo_id IS NULL OR m.status<>N'ATIVO' OR m.versao<>p.modelo_versao
                   OR m.algoritmo_versao<>N'FELLEGI_SUNTER_DECISION_EVIDENCE_COMPOSITE_NOMINAL_V9'
                   -- Canonical UTF-16 SQL Server serialization, field order fixed.
                   -- The digest is sealed independently in an append-only
                   -- DT-15 authorization, not recomputed in the policy row.
                   OR NOT EXISTS(
                       SELECT 1
                       FROM auditoria.v9_dt10_lower_policy_autorizacao pa WITH(HOLDLOCK)
                       WHERE pa.aprovacao_id=p.aprovacao_id
                         AND pa.politica_versao=p.politica_versao
                         AND pa.politica_sha256=HASHBYTES('SHA2_256',CONCAT(
                             N'JORNADA_DT10_V9_POLICY_V1|',p.politica_versao,N'|',
                             CONVERT(NVARCHAR(36),p.modelo_id),N'|',
                             CONVERT(NVARCHAR(20),p.modelo_versao),N'|',
                             CONVERT(VARCHAR(64),p.modelo_fingerprint,2),N'|',
                             CONVERT(VARCHAR(64),p.fit_fingerprint,2),N'|',
                             CONVERT(VARCHAR(64),p.snapshot_sha256,2),N'|',
                             CONVERT(NVARCHAR(40),p.limiar_inferior),N'|',
                             CONVERT(NVARCHAR(40),p.limiar_superior)))
                          AND CHARINDEX(
                              N'DT10_POLICY_SHA256='+
                                  CONVERT(NVARCHAR(64),pa.politica_sha256,2),
                              a.motivo COLLATE Latin1_General_100_BIN2)>0)
                   OR a.aprovacao_id IS NULL OR a.acao<>N'ACTIVATE'
                   OR a.modelo_id<>p.modelo_id OR a.modelo_snapshot_sha256<>p.modelo_fingerprint
                   OR a.dossie_sha256 IS NULL
                   OR a.modelo_linkage_aprovacao_id<>(
                       SELECT MAX(a2.modelo_linkage_aprovacao_id)
                       FROM auditoria.modelo_linkage_aprovacao a2 WITH(HOLDLOCK)
                       WHERE a2.modelo_id=p.modelo_id AND a2.acao=N'ACTIVATE')
                   OR COALESCE(l.motivo_publicacao,N'')<>N'NOVA_IDENTIDADE_LIMIAR_INFERIOR_V9_GOVERNADO'
                   OR l.universo_referencia<>CONCAT(N'V9_SNAPSHOT_SHA256:',
                         CONVERT(VARCHAR(64),p.snapshot_sha256,2))
                   OR HASHBYTES('SHA2_256',p.snapshot_bytes)<>p.snapshot_sha256
                   OR COALESCE(ISJSON(CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8),0)<>1
                   OR COALESCE(JSON_VALUE(CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.SchemaVersion'),N'')<>N'V9_FITTED_SNAPSHOT_V3'
                   OR COALESCE(JSON_VALUE(CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.CandidateGrouping.CandidateGrouping'),N'')<>N'GOLD'
                   OR LEN(COALESCE(JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.FitFingerprintSha256'),N''))<>64
                   OR TRY_CONVERT(BINARY(32),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.FitFingerprintSha256'),2) IS NULL
                   OR TRY_CONVERT(BINARY(32),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.FitFingerprintSha256'),2)<>p.fit_fingerprint
                   OR TRY_CONVERT(DECIMAL(18,8),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.Threshold')) IS NULL
                   OR TRY_CONVERT(DECIMAL(18,8),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.Threshold'))<>p.limiar_superior
                   OR LEN(COALESCE(JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.GoldParentSnapshotSha256'),N''))<>64
                   OR TRY_CONVERT(BINARY(32),JSON_VALUE(
                         CONVERT(VARCHAR(MAX),p.snapshot_bytes)
                         COLLATE Latin1_General_100_CI_AS_SC_UTF8,
                         '$.GoldParentSnapshotSha256'),2) IS NULL))
            THROW 51830, 'DT-10 V9: flag, modelo ATIVO, aprovacao DT-15 ou snapshot/fit divergem.', 1;

        -- The DT-15 approval must still match the CURRENT model and dossier,
        -- not merely an ID copied into a policy row.
        DECLARE @v9_modelo UNIQUEIDENTIFIER, @v9_fingerprint BINARY(32),
                @v9_atual BINARY(32), @v9_dossie BINARY(32),
                @v9_politica NVARCHAR(120);
        SELECT TOP(1) @v9_modelo=p.modelo_id,
                      @v9_fingerprint=p.modelo_fingerprint,
                      @v9_dossie=a.dossie_sha256,
                      @v9_politica=p.politica_versao
        FROM #dt10_leaders l
        JOIN identidade.v9_dt10_lower_policy p WITH(HOLDLOCK)
          ON p.politica_versao=l.politica_publicacao_versao
        JOIN auditoria.modelo_linkage_aprovacao a WITH(HOLDLOCK)
          ON a.aprovacao_id=p.aprovacao_id
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.raw_motivo=N'LIMIAR_INFERIOR_V9_GOVERNADO';
        IF EXISTS(SELECT 1 FROM #dt10_leaders l
                  WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
                    AND l.raw_motivo=N'LIMIAR_INFERIOR_V9_GOVERNADO'
                    AND (l.modelo_id<>@v9_modelo OR l.politica_publicacao_versao<>@v9_politica))
            THROW 51832, 'DT-10 V9: run mistura politicas ou modelos inferiores.', 1;
        EXEC auditoria.sp_calcular_fingerprint_modelo_linkage
             @modelo_id=@v9_modelo,@fingerprint=@v9_atual OUTPUT;
        IF @v9_atual IS NULL OR @v9_atual<>@v9_fingerprint
            THROW 51831, 'DT-10 V9: fingerprint do modelo mudou apos aprovacao.', 1;
        -- sp_assert_dossie_decisao_modelo_linkage is a PRE-ACTIVATION
        -- guard: it requires the old active model to remain unchanged.
        -- Recalling it after ACTIVATE would reject every legitimate run.
        -- Verify the approved dossier's immutable fingerprint, completeness
        -- and expiry against the now-active V9 model instead.
        IF NOT EXISTS(
            SELECT 1
            FROM auditoria.modelo_linkage_dossie_decisao d WITH(HOLDLOCK)
            WHERE d.modelo_id=@v9_modelo AND d.dossie_sha256=@v9_dossie
              AND d.modelo_snapshot_sha256=@v9_fingerprint
              AND d.estado=N'COMPLETO' AND d.valido_ate>SYSDATETIMEOFFSET()
              -- Synthetic DEV evidence may prove SQL behavior but cannot
              -- authorize canonical V9 lower-band publication. A declared
              -- representative origin is necessary, never sufficient for
              -- institutional certification or TEST release.
              AND d.origem_evidencia IN(N'REPRESENTATIVA_HML',N'REPRESENTATIVA_PROD')
              AND d.modelo_linkage_dossie_decisao_id=(
                  SELECT MAX(d2.modelo_linkage_dossie_decisao_id)
                  FROM auditoria.modelo_linkage_dossie_decisao d2 WITH(HOLDLOCK)
                  WHERE d2.modelo_id=@v9_modelo AND d2.dossie_sha256=@v9_dossie))
            THROW 51833, 'DT-10 V9: dossie DT-15 aprovado ausente, expirado ou divergente.', 1;
    END;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND (l.raw_status<>N'NAO_RESOLVIDO' OR l.raw_motivo IS NULL
               OR (l.raw_motivo NOT LIKE N'SEM[_]CANDIDATO[_]%'
                   AND l.raw_motivo<>N'LIMIAR_INFERIOR_V9_GOVERNADO')))
        THROW 51810, 'DT-10: NOVA_IDENTIDADE exige sem candidato ou V9 governado.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND (l.universo_referencia IS NULL OR LTRIM(RTRIM(l.universo_referencia))=N''))
        THROW 51811, 'DT-10: referência de universo completo ausente.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.current_state=N'REFERENCIA' AND l.current_uuid<>l.initial_uuid)
        THROW 51812, 'DT-10: referência estabelecida requer recomposição governada.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'NOVA_IDENTIDADE'
          AND l.current_state<>N'REFERENCIA' AND l.ultimo_destino_externo_uuid IS NOT NULL)
        THROW 51813, 'DT-10: associação externa histórica exige recomposição.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'INDEFINIDA'
          AND (l.pessoa_uuid_publicado IS NOT NULL
               OR l.status_publicacao NOT IN(N'NAO_RESOLVIDO',N'CONFLITO')))
        THROW 51814, 'DT-10: indefinição não pode escolher destino.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND l.resultado_publicacao=N'INDEFINIDA'
          AND l.current_state=N'REFERENCIA')
        THROW 51815, 'DT-10: indefinição não pode apagar referência estabelecida.', 1;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        WHERE l.replay_version IS NULL AND
              (l.resultado_publicacao IS NULL OR
               l.resultado_publicacao NOT IN(
                   N'ASSOCIACAO_EXISTENTE',N'NOVA_IDENTIDADE',N'INDEFINIDA')))
        THROW 51816, 'DT-10: resultado de publicação desconhecido.', 1;

    -- Todas as propostas passaram pelas guardas de integridade e DT-15.
    -- Escolher somente entre as versões confirmadas no corte. Para pendência,
    -- a linha de trabalho fornece apenas os metadados comuns de run/política.
    -- Nenhuma observação representa a origem pendente no evento ou no recibo.
    IF EXISTS(SELECT 1 FROM #vigencia WHERE estado='VIGENTE_NO_RUN' AND representante_observacao_id IS NULL)
        THROW 52990,'DT-10: representante de vigencia nao determinada.',1;
    ;WITH posicoes AS (
        SELECT l.pessoa_origem_id,l.leader_observacao_id,
               ROW_NUMBER() OVER(PARTITION BY l.pessoa_origem_id ORDER BY
                   CASE WHEN l.leader_observacao_id=v.representante_observacao_id THEN 0 ELSE 1 END,
                   l.leader_observacao_id) AS posicao
        FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    )
    DELETE l FROM #dt10_leaders l JOIN posicoes p ON p.pessoa_origem_id=l.pessoa_origem_id
        AND p.leader_observacao_id=l.leader_observacao_id WHERE p.posicao>1;

    -- A própria vigente com candidato rejeitado nunca usa o caminho de
    -- ausência para criar identidade. Preservar o motivo bruto e o destino
    -- ausente do caso V8 abaixo do limiar que já propunha INDEFINIDA.
    UPDATE v SET estado='CANDIDATO_SEM_ASSOCIACAO'
    FROM #vigencia v
    WHERE v.estado='VIGENTE_NO_RUN'
      AND EXISTS(
          SELECT 1 FROM identidade.linkage_run_vigencia_versao m
          JOIN identidade.linkage_resultado r ON r.linkage_run_id=m.linkage_run_id
              AND r.pessoa_observacao_id=m.pessoa_observacao_id
          WHERE m.linkage_run_id=@linkage_run_id AND m.pessoa_origem_id=v.pessoa_origem_id
            AND r.resultado_publicacao IN(N'NOVA_IDENTIDADE',N'INDEFINIDA')
            AND r.pessoa_uuid_resolvido IS NULL
            AND (r.melhor_candidato_uuid IS NOT NULL OR r.segundo_candidato_uuid IS NOT NULL));

    UPDATE l SET needs_event=CASE WHEN l.current_state IN(N'REFERENCIA',N'INDEFINIDA') OR l.replay_version IS NOT NULL THEN 0 ELSE 1 END,
        resultado_publicacao=N'INDEFINIDA',status_publicacao=N'NAO_RESOLVIDO',pessoa_uuid_publicado=NULL
    FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    WHERE v.estado<>'VIGENTE_NO_RUN';

    -- Composição e GOLD usam o applock por UUID; adquirir uma vez por referência
    -- DISTINTA em ordem estável. O ledger e os updates abaixo são integralmente
    -- set-based; não há cursor/procedure escalar por pessoa_origem.
    SELECT DISTINCT pessoa_uuid_publicado AS target_uuid
    INTO #dt10_references
    FROM #dt10_leaders
    WHERE needs_event=1 AND pessoa_uuid_publicado IS NOT NULL;

    DECLARE @last_uuid UNIQUEIDENTIFIER=NULL, @next_uuid UNIQUEIDENTIFIER,
            @reference_lock INT, @resource NVARCHAR(255);
    WHILE 1=1
    BEGIN
        SELECT TOP(1) @next_uuid=target_uuid
        FROM #dt10_references
        WHERE @last_uuid IS NULL OR target_uuid>@last_uuid
        ORDER BY target_uuid;
        IF @@ROWCOUNT=0 BREAK;

        SET @resource=N'JORNADA:COMPOSICAO:REF:'+LOWER(CONVERT(NVARCHAR(36),@next_uuid));
        EXEC @reference_lock=sys.sp_getapplock
            @Resource=@resource,@LockMode=N'Exclusive',
            @LockOwner=N'Transaction',@LockTimeout=30000;
        IF @reference_lock<0
            THROW 51817, 'DT-10: falha no lock da referência para composição.', 1;
        SET @last_uuid=@next_uuid;
    END;

    DECLARE @now DATETIMEOFFSET(7)=TODATETIMEOFFSET(SYSUTCDATETIME(),'+00:00');

    INSERT identidade.pessoa_origem_progressiva_evento(
        evento_id,pessoa_origem_id,versao,tipo,estado,canonical_uuid,
        expected_version,resultado,target_uuid,evidencia_referencia,
        politica_versao,modelo_versao,universo_referencia,completo,
        ocorrido_em,linkage_run_id)
    SELECT NEWID(),l.pessoa_origem_id,l.current_version+1,'RESOLUCAO',
           CASE WHEN l.resultado_publicacao=N'INDEFINIDA' THEN 'INDEFINIDA' ELSE 'REFERENCIA' END,
           CASE WHEN l.resultado_publicacao=N'INDEFINIDA' THEN NULL ELSE l.pessoa_uuid_publicado END,
           l.current_version,l.resultado_publicacao,
           CASE WHEN l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                  THEN l.pessoa_uuid_publicado ELSE NULL END,
           CASE WHEN v.estado<>'VIGENTE_NO_RUN'
                THEN CONCAT(N'LINKAGE_RUN:',@linkage_run_id,N':VIGENCIA:',v.estado,N':ORIGEM:',l.pessoa_origem_id)
                ELSE CONCAT(N'LINKAGE_RUN:',@linkage_run_id,N':OBS:',l.leader_observacao_id) END,
           l.politica_publicacao_versao,
           CONCAT(N'LINKAGE:',CONVERT(NVARCHAR(36),l.modelo_id),
                  N':V',CONVERT(NVARCHAR(12),l.modelo_versao)),
           l.universo_referencia,1,@now,@linkage_run_id
    FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    WHERE l.needs_event=1;

    UPDATE p
       SET canonical_uuid=CASE WHEN l.resultado_publicacao=N'INDEFINIDA'
                               THEN NULL ELSE l.pessoa_uuid_publicado END,
           estado=CASE WHEN l.resultado_publicacao=N'INDEFINIDA' THEN 'INDEFINIDA' ELSE 'REFERENCIA' END,
           versao=l.current_version+1,
           ultima_resolucao_em=@now,
           ultimo_destino_externo_uuid=CASE
             WHEN l.resultado_publicacao=N'ASSOCIACAO_EXISTENTE'
                   AND l.pessoa_uuid_publicado<>l.initial_uuid THEN l.pessoa_uuid_publicado
             WHEN l.resultado_publicacao=N'NOVA_IDENTIDADE' THEN NULL
             ELSE p.ultimo_destino_externo_uuid END,
           atualizado_em=@now
    FROM identidade.pessoa_origem_progressiva p
    JOIN #dt10_leaders l ON l.pessoa_origem_id=p.pessoa_origem_id
    WHERE l.needs_event=1;

    -- Materializar vínculos anteriores antes de publicar o run. A view
    -- corrente seleciona apenas linkage_run PUBLICADO e vínculos protegidos.
    SELECT x.pessoa_observacao_id,c.pessoa_uuid,c.status,c.motivo
    INTO #anteriores
    FROM #dt10_rows x JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.v_vinculo_corrente c ON c.pessoa_observacao_id=x.pessoa_observacao_id
    WHERE v.estado<>'VIGENTE_NO_RUN' AND c.status=N'RESOLVIDO' AND c.pessoa_uuid IS NOT NULL;

    -- Uma precedência individual mantém o controle sobre a origem. Mesmo
    -- quando o ledger probabilístico não é atingível, nenhuma irmã nova
    -- pode conservar uma proposta positiva proveniente de um corte pendente.
    UPDATE r SET
        resultado_publicacao=IIF(a.pessoa_uuid IS NULL,N'INDEFINIDA',N'ASSOCIACAO_EXISTENTE'),
        pessoa_uuid_publicado=a.pessoa_uuid,
        status_publicacao=COALESCE(a.status,IIF(r.status=N'CONFLITO',N'CONFLITO',N'NAO_RESOLVIDO')),
        motivo_publicacao=COALESCE(a.motivo,CONCAT(N'VIGENCIA_',v.estado))
    FROM #dt10_rows x JOIN #vigencia v ON v.pessoa_origem_id=x.pessoa_origem_id
    JOIN identidade.linkage_resultado r ON r.linkage_resultado_id=x.linkage_resultado_id
    LEFT JOIN #anteriores a ON a.pessoa_observacao_id=x.pessoa_observacao_id
    WHERE x.protegido=0 AND v.estado<>'VIGENTE_NO_RUN'
      AND EXISTS(SELECT 1 FROM #dt10_rows y WHERE y.pessoa_origem_id=x.pessoa_origem_id AND y.protegido=1);
    -- A observação líder conserva sua decisão derivada do score. As demais
    -- observações da origem recebem somente a referência efetivamente publicada.
    UPDATE r
       SET progressiva_versao=COALESCE(e.versao,p.versao),
           resultado_publicacao=CASE
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN IIF(a.pessoa_uuid IS NULL,N'INDEFINIDA',N'ASSOCIACAO_EXISTENTE')
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.resultado_publicacao
             WHEN p.estado=N'REFERENCIA' THEN N'ASSOCIACAO_EXISTENTE' ELSE N'INDEFINIDA' END,
           pessoa_uuid_publicado=CASE
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN a.pessoa_uuid
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.pessoa_uuid_publicado
             WHEN p.estado=N'REFERENCIA' THEN p.canonical_uuid ELSE NULL END,
           status_publicacao=CASE
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN COALESCE(a.status,IIF(r.status=N'CONFLITO',N'CONFLITO',N'NAO_RESOLVIDO'))
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.status_publicacao
             WHEN p.estado=N'REFERENCIA' THEN N'RESOLVIDO'
             WHEN r.status=N'CONFLITO' THEN N'CONFLITO' ELSE N'NAO_RESOLVIDO' END,
           motivo_publicacao=CASE
             WHEN v.estado=N'CANDIDATO_SEM_ASSOCIACAO' AND r.pessoa_observacao_id=v.representante_observacao_id
                  AND r.resultado_publicacao=N'INDEFINIDA' AND a.pessoa_uuid IS NULL THEN r.motivo_publicacao
             WHEN v.estado<>'VIGENTE_NO_RUN' THEN COALESCE(a.motivo,CONCAT(N'VIGENCIA_',v.estado))
             WHEN r.pessoa_observacao_id=l.leader_observacao_id THEN r.motivo_publicacao
             WHEN p.estado=N'REFERENCIA' THEN N'REFERENCIA_PROGRESSIVA_PROPAGADA_NA_ORIGEM'
             ELSE N'INDEFINICAO_PROGRESSIVA_PROPAGADA_NA_ORIGEM' END
    FROM identidade.linkage_resultado r
    JOIN silver.pessoa_observacao po
      ON po.pessoa_observacao_id=r.pessoa_observacao_id
    JOIN #dt10_leaders l ON l.pessoa_origem_id=po.pessoa_origem_id
    JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    LEFT JOIN #anteriores a ON a.pessoa_observacao_id=r.pessoa_observacao_id
    JOIN identidade.pessoa_origem_progressiva p
      ON p.pessoa_origem_id=l.pessoa_origem_id
    LEFT JOIN identidade.pessoa_origem_progressiva_evento e
      ON e.pessoa_origem_id=l.pessoa_origem_id AND e.linkage_run_id=@linkage_run_id
    WHERE r.linkage_run_id=@linkage_run_id;

    IF EXISTS(
        SELECT 1 FROM #dt10_leaders l
        JOIN identidade.linkage_resultado r
          ON r.linkage_run_id=@linkage_run_id
         AND r.pessoa_observacao_id=l.leader_observacao_id
        WHERE r.progressiva_versao IS NULL)
        THROW 51821, 'DT-10: origem sem versão progressiva após publicação em lote.', 1;

    INSERT identidade.linkage_run_decisao_origem(linkage_run_id,pessoa_origem_id,estado,representante_observacao_id,progressiva_versao)
    SELECT @linkage_run_id,l.pessoa_origem_id,v.estado,
           CASE WHEN v.estado='VIGENTE_NO_RUN' THEN v.representante_observacao_id END,p.versao
    FROM #dt10_leaders l JOIN #vigencia v ON v.pessoa_origem_id=l.pessoa_origem_id
    JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=l.pessoa_origem_id;
END;
GO

IF EXISTS (SELECT 1 FROM sys.extended_properties WHERE class=0 AND name=N'Jornada.IncrementalPublication')
    EXEC sys.sp_updateextendedproperty @name=N'Jornada.IncrementalPublication',@value=N'20261203';
ELSE EXEC sys.sp_addextendedproperty @name=N'Jornada.IncrementalPublication',@value=N'20261203';
COMMIT TRANSACTION;
GO
