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

    -- Aplicação por atributo na mesma transação da recomposição escalar ou em lote.
    -- Sem documento admissível, a projeção cadastral conserva seus valores.
    IF EXISTS (SELECT 1 FROM silver.documento_evidencia_valor)
    BEGIN
        ;WITH selecionadas AS (
            SELECT r.pessoa_uuid,
                   MAX(CASE WHEN r.atributo_codigo=N'CPF' THEN r.valor_original END) cpf,
                   MAX(CASE WHEN r.atributo_codigo=N'NOME_COMPLETO' THEN r.valor_original END) nome,
                   MAX(CASE WHEN r.atributo_codigo=N'NOME_MAE' THEN r.valor_original END) mae,
                   MAX(CASE WHEN r.atributo_codigo=N'DATA_NASCIMENTO' THEN CONVERT(date,r.valor_original,23) END) nascimento
            FROM gold.vw_referencia_documental_por_atributo r
            JOIN inserted i ON i.pessoa_uuid=r.pessoa_uuid
            WHERE r.estado=N'SELECIONADA'
            GROUP BY r.pessoa_uuid
        )
        UPDATE g SET
            cpf=COALESCE(m.identificador,a.cpf COLLATE DATABASE_DEFAULT,s.cpf,g.cpf),
            status_cpf=CASE WHEN COALESCE(m.identificador,a.cpf COLLATE DATABASE_DEFAULT,s.cpf) IS NOT NULL THEN N'PRESENTE' ELSE g.status_cpf END,
            nome_completo=COALESCE(s.nome,g.nome_completo),
            nome_mae=COALESCE(s.mae,g.nome_mae),
            data_nascimento=COALESCE(s.nascimento,g.data_nascimento),
            completude_nucleo=CASE WHEN COALESCE(s.nome,g.nome_completo) IS NULL OR COALESCE(s.mae,g.nome_mae) IS NULL
                                   OR COALESCE(s.nascimento,g.data_nascimento) IS NULL THEN N'PARCIAL' ELSE N'COMPLETO' END
        FROM gold.pessoa g
        JOIN selecionadas s ON s.pessoa_uuid=g.pessoa_uuid
        LEFT JOIN identidade.cpf_ancora a ON a.pessoa_uuid=g.pessoa_uuid
        OUTER APPLY (SELECT TOP (1) im.identificador FROM identidade.identity_map im
                     WHERE im.pessoa_uuid=g.pessoa_uuid AND im.tipo=N'CPF' AND im.estado=N'ATIVO' AND im.vigencia_fim IS NULL
                     ORDER BY im.vigencia_inicio DESC,im.identity_map_id DESC) m;
    END;

    ;WITH chave AS(
        SELECT i.pessoa_uuid,
               LEFT(src.nome_cmp,CHARINDEX(N' ',src.nome_cmp+N' ')-1) AS nome_publicacao_normalizado
        FROM inserted i
        JOIN gold.pessoa atual ON atual.pessoa_uuid=i.pessoa_uuid
        OUTER APPLY(
            SELECT TOP(1) po.nome_cmp
            FROM identidade.fn_observacoes_resolvidas_por_uuid(i.pessoa_uuid) vc
            JOIN silver.pessoa_observacao po ON po.pessoa_observacao_id=vc.pessoa_observacao_id
            WHERE po.nome_completo=atual.nome_completo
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
