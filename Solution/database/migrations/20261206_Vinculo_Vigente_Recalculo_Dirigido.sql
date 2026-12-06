SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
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
    -- O plano da publicação em lote pode ficar em cache antes da escrita do Processor.
    -- Separar as instruções conserva o plano pontual inclusive depois de um lote grande.
    IF (SELECT COUNT_BIG(*) FROM @observacoes)<=8
    BEGIN
        INSERT identidade.vinculo_vigente(vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,
                                          score,status,motivo,modelo_id,linkage_run_id,resolvido_em)
        SELECT v.vinculo_id,v.pessoa_observacao_id,v.pessoa_uuid,v.metodo_resolucao,
               v.score,v.status,v.motivo,v.modelo_id,v.linkage_run_id,v.resolvido_em
        FROM (SELECT TOP (8) pessoa_observacao_id FROM @observacoes ORDER BY pessoa_observacao_id) o
        CROSS APPLY (
            -- O limite bigint preserva todas as linhas da chave e mantém o predicado correlacionado.
            SELECT TOP (9223372036854775807) vc.*
            FROM identidade.v_calculo_vinculo_corrente vc
            WHERE vc.pessoa_observacao_id=o.pessoa_observacao_id
        ) v;
        RETURN;
    END;
    INSERT identidade.vinculo_vigente(vinculo_id,pessoa_observacao_id,pessoa_uuid,metodo_resolucao,score,status,motivo,modelo_id,linkage_run_id,resolvido_em)
    SELECT v.vinculo_id,v.pessoa_observacao_id,v.pessoa_uuid,v.metodo_resolucao,v.score,v.status,v.motivo,v.modelo_id,v.linkage_run_id,v.resolvido_em
    FROM @observacoes o JOIN identidade.v_calculo_vinculo_corrente v ON v.pessoa_observacao_id=o.pessoa_observacao_id;
END;
GO
