-- Classe A. O cálculo canônico anterior continua disponível para a conferência por corte.
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET XACT_ABORT ON;
BEGIN TRANSACTION;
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
      AND i.status IN (N'NAO_RESOLVIDO',N'CONFLITO') AND i.pessoa_uuid IS NULL
      AND i.metodo_resolucao IN (N'PENDENTE_PROBABILISTICO',N'LINKAGE_PROBABILISTICO')
) ref;
GO
IF OBJECT_ID(N'identidade.vinculo_vigente',N'U') IS NULL
BEGIN
    SELECT TOP (0) vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em
    INTO identidade.vinculo_vigente FROM identidade.v_calculo_vinculo_corrente;
    ALTER TABLE identidade.vinculo_vigente ALTER COLUMN pessoa_observacao_id BIGINT NOT NULL;
    ALTER TABLE identidade.vinculo_vigente ADD CONSTRAINT PK_vinculo_vigente PRIMARY KEY (pessoa_observacao_id);
    CREATE INDEX IX_vinculo_vigente_pessoa ON identidade.vinculo_vigente(pessoa_uuid,pessoa_observacao_id);
END;
IF TYPE_ID(N'identidade.ObservacoesVinculo') IS NULL
    EXEC(N'CREATE TYPE identidade.ObservacoesVinculo AS TABLE(pessoa_observacao_id BIGINT NOT NULL PRIMARY KEY)');
GO
CREATE OR ALTER PROCEDURE identidade.sp_atualizar_vinculo_vigente
    @observacoes identidade.ObservacoesVinculo READONLY
AS
BEGIN
    SET NOCOUNT ON;
    IF NOT EXISTS(SELECT 1 FROM @observacoes) RETURN;
    IF @@TRANCOUNT=0 THROW 52994,'Atualizacao de vinculo exige transacao.',1;
    -- Serializa inclusive observações que ainda não têm linha vigente.
    DECLARE @existentes bigint;
    SELECT @existentes=COUNT_BIG(v.pessoa_observacao_id)
    FROM @observacoes o LEFT JOIN identidade.vinculo_vigente v WITH (UPDLOCK,HOLDLOCK,FORCESEEK)
        ON v.pessoa_observacao_id=o.pessoa_observacao_id;
    DELETE v FROM identidade.vinculo_vigente v
        JOIN @observacoes o ON v.pessoa_observacao_id=o.pessoa_observacao_id;
    INSERT identidade.vinculo_vigente(vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em)
    SELECT v.vinculo_id,v.pessoa_observacao_id,v.pessoa_uuid,v.metodo_resolucao,v.score,v.status,v.motivo,v.modelo_id,v.linkage_run_id,v.resolvido_em
    FROM @observacoes o JOIN identidade.v_calculo_vinculo_corrente v ON v.pessoa_observacao_id=o.pessoa_observacao_id;
END;
GO
CREATE OR ALTER TRIGGER identidade.tr_vigente_vinculo_fonte ON identidade.vinculo_fonte
AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @observacoes identidade.ObservacoesVinculo;
    INSERT @observacoes(pessoa_observacao_id)
    SELECT pessoa_observacao_id FROM inserted UNION SELECT pessoa_observacao_id FROM deleted;
    EXEC identidade.sp_atualizar_vinculo_vigente @observacoes;
END;
GO
CREATE OR ALTER TRIGGER identidade.tr_vigente_linkage_resultado ON identidade.linkage_resultado
AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @observacoes identidade.ObservacoesVinculo;
    INSERT @observacoes(pessoa_observacao_id)
    SELECT r.pessoa_observacao_id FROM inserted r
    JOIN identidade.linkage_run l ON l.linkage_run_id=r.linkage_run_id
    WHERE l.status=N'PUBLICADO' AND r.resultado_publicacao IS NOT NULL AND r.status_publicacao IS NOT NULL AND r.publicado_em IS NOT NULL
    UNION
    SELECT r.pessoa_observacao_id FROM deleted r
    JOIN identidade.linkage_run l ON l.linkage_run_id=r.linkage_run_id
    WHERE l.status=N'PUBLICADO' AND r.resultado_publicacao IS NOT NULL AND r.status_publicacao IS NOT NULL AND r.publicado_em IS NOT NULL;
    EXEC identidade.sp_atualizar_vinculo_vigente @observacoes;
END;
GO
CREATE OR ALTER TRIGGER silver.tr_vigente_pessoa_observacao ON silver.pessoa_observacao
-- Ambos os ramos individuais exigem observação existente por FK. O INSERT da observação
-- ainda não pode produzir vínculo. O Processor recebe o id com OUTPUT INSERTED.
AFTER UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @observacoes identidade.ObservacoesVinculo;
    INSERT @observacoes(pessoa_observacao_id)
    SELECT pessoa_observacao_id FROM inserted UNION SELECT pessoa_observacao_id FROM deleted;
    EXEC identidade.sp_atualizar_vinculo_vigente @observacoes;
END;
GO
CREATE OR ALTER TRIGGER identidade.tr_vigente_pessoa_origem_progressiva ON identidade.pessoa_origem_progressiva
AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @observacoes identidade.ObservacoesVinculo;
    INSERT @observacoes(pessoa_observacao_id)
    SELECT po.pessoa_observacao_id FROM silver.pessoa_observacao po
    JOIN (SELECT pessoa_origem_id FROM inserted WHERE estado='REFERENCIA'
          UNION SELECT pessoa_origem_id FROM deleted WHERE estado='REFERENCIA') origens
      ON origens.pessoa_origem_id=po.pessoa_origem_id;
    EXEC identidade.sp_atualizar_vinculo_vigente @observacoes;
END;
GO
EXEC sys.sp_settriggerorder @triggername=N'identidade.tr_vigente_pessoa_origem_progressiva',@order='First',@stmttype='UPDATE';
GO
CREATE OR ALTER TRIGGER identidade.tr_vigente_pessoa_origem_progressiva_evento ON identidade.pessoa_origem_progressiva_evento
AFTER INSERT AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @observacoes identidade.ObservacoesVinculo;
    INSERT @observacoes(pessoa_observacao_id)
    SELECT po.pessoa_observacao_id FROM silver.pessoa_observacao po
    JOIN (SELECT DISTINCT e.pessoa_origem_id
          FROM inserted e JOIN identidade.pessoa_origem_progressiva p ON p.pessoa_origem_id=e.pessoa_origem_id
          WHERE e.estado='REFERENCIA' AND e.completo=1 AND p.estado='REFERENCIA'
            AND p.versao=e.versao AND p.canonical_uuid=e.canonical_uuid) origens
      ON origens.pessoa_origem_id=po.pessoa_origem_id;
    EXEC identidade.sp_atualizar_vinculo_vigente @observacoes;
END;
GO
CREATE OR ALTER TRIGGER identidade.tr_vigente_linkage_run ON identidade.linkage_run
AFTER INSERT,UPDATE,DELETE AS
BEGIN
    SET NOCOUNT ON;
    DECLARE @observacoes identidade.ObservacoesVinculo;
    ;WITH runs AS (
        SELECT linkage_run_id FROM inserted WHERE status=N'PUBLICADO'
        UNION SELECT linkage_run_id FROM deleted WHERE status=N'PUBLICADO'
    )
    INSERT @observacoes(pessoa_observacao_id)
    SELECT r.pessoa_observacao_id FROM identidade.linkage_resultado r
        JOIN runs l ON l.linkage_run_id=r.linkage_run_id
    UNION
    SELECT po.pessoa_observacao_id FROM identidade.pessoa_origem_progressiva_evento e
        JOIN runs l ON l.linkage_run_id=e.linkage_run_id
        JOIN silver.pessoa_observacao po ON po.pessoa_origem_id=e.pessoa_origem_id;
    EXEC identidade.sp_atualizar_vinculo_vigente @observacoes;
END;
GO
-- O DDL dos gatilhos permanece bloqueado até o commit, inclusive na reinstalação.
DELETE FROM identidade.vinculo_vigente;
INSERT identidade.vinculo_vigente(vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em)
SELECT vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em FROM identidade.v_calculo_vinculo_corrente;
GO
CREATE OR ALTER VIEW identidade.v_vinculo_corrente AS
SELECT vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em FROM identidade.vinculo_vigente;
GO
CREATE OR ALTER PROCEDURE identidade.sp_conferir_vinculo_vigente AS
BEGIN
    SET NOCOUNT ON;
    IF EXISTS (SELECT pessoa_observacao_id FROM identidade.v_calculo_vinculo_corrente
               GROUP BY pessoa_observacao_id HAVING COUNT_BIG(*)>1)
       OR EXISTS (SELECT * FROM identidade.v_calculo_vinculo_corrente EXCEPT SELECT * FROM identidade.v_vinculo_corrente)
       OR EXISTS (SELECT * FROM identidade.v_vinculo_corrente EXCEPT SELECT * FROM identidade.v_calculo_vinculo_corrente)
        THROW 52995,'Vinculo vigente diverge do calculo de referencia.',1;
END;
GO
EXEC identidade.sp_conferir_vinculo_vigente;
COMMIT TRANSACTION;
GO
