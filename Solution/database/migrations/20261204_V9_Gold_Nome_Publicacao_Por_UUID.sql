SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
CREATE OR ALTER TRIGGER gold.tr_pessoa_nome_publicacao
ON gold.pessoa
AFTER INSERT,UPDATE
AS
BEGIN
    SET NOCOUNT ON;
    IF TRIGGER_NESTLEVEL(OBJECT_ID('gold.tr_pessoa_nome_publicacao'),'AFTER','DML')>1 RETURN;

    ;WITH chave AS(
        SELECT i.pessoa_uuid,
               LEFT(src.nome_cmp,CHARINDEX(N' ',src.nome_cmp+N' ')-1) AS nome_publicacao_normalizado
        FROM inserted i
        OUTER APPLY(
            SELECT TOP(1) po.nome_cmp
            FROM identidade.fn_observacoes_resolvidas_por_uuid(i.pessoa_uuid) vc
            JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=vc.pessoa_observacao_id
            WHERE po.nome_completo=i.nome_completo
              AND NULLIF(LTRIM(RTRIM(po.nome_cmp)),N'') IS NOT NULL
            ORDER BY po.source_as_of DESC,po.pessoa_observacao_id DESC
        ) src
    )
    UPDATE g
    SET nome_publicacao_normalizado=c.nome_publicacao_normalizado,
        nome_publicacao_metodo_versao=CASE WHEN c.nome_publicacao_normalizado IS NULL THEN NULL ELSE N'IBGE_CENSO_2022_NOMES_PUBLICACAO_V1' END,
        nome_publicacao_normalizacao_versao=CASE WHEN c.nome_publicacao_normalizado IS NULL THEN NULL ELSE N'IDENTITY_NORMALIZATION_V1' END
    FROM gold.pessoa g
    JOIN chave c ON c.pessoa_uuid=g.pessoa_uuid
    WHERE ISNULL(g.nome_publicacao_normalizado,N'')<>ISNULL(c.nome_publicacao_normalizado,N'')
       OR ISNULL(g.nome_publicacao_metodo_versao,N'')<>CASE WHEN c.nome_publicacao_normalizado IS NULL THEN N'' ELSE N'IBGE_CENSO_2022_NOMES_PUBLICACAO_V1' END
       OR ISNULL(g.nome_publicacao_normalizacao_versao,N'')<>CASE WHEN c.nome_publicacao_normalizado IS NULL THEN N'' ELSE N'IDENTITY_NORMALIZATION_V1' END;
END;
GO
