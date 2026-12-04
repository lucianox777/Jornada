SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
GO
-- A referência de cada campo usa apenas ocorrências já validadas e admissíveis.
-- A coleção RG e a auditoria de todas as ocorrências continuam nas views da #903.
CREATE OR ALTER VIEW gold.vw_referencia_documental_por_atributo
AS
WITH classes AS (
    SELECT c.*, CASE WHEN c.classe_evidencia=N'DOCUMENTO' THEN 1 ELSE 2 END prioridade
    FROM gold.vw_documento_evidencia_candidato_uuid c
    WHERE c.atributo_codigo IN (N'CPF',N'NOME_COMPLETO',N'DATA_NASCIMENTO',N'NOME_MAE')
), prioridades AS (
    SELECT c.*,MIN(prioridade) OVER(PARTITION BY pessoa_uuid,atributo_codigo) primeira_classe
    FROM classes c
), datas AS (
    SELECT c.*,MAX(data_evidencia) OVER(PARTITION BY pessoa_uuid,atributo_codigo) data_mais_recente,
           COUNT_BIG(*) OVER(PARTITION BY pessoa_uuid,atributo_codigo) total,
           COUNT_BIG(data_evidencia) OVER(PARTITION BY pessoa_uuid,atributo_codigo) datadas
    FROM prioridades c WHERE prioridade=primeira_classe
), topo AS (
    SELECT c.*,
           MIN(valor_original COLLATE Latin1_General_100_BIN2) OVER(PARTITION BY pessoa_uuid,atributo_codigo) primeiro_valor,
           MAX(valor_original COLLATE Latin1_General_100_BIN2) OVER(PARTITION BY pessoa_uuid,atributo_codigo) ultimo_valor,
           ROW_NUMBER() OVER(PARTITION BY pessoa_uuid,atributo_codigo ORDER BY
                 base_origem_codigo COLLATE Latin1_General_100_BIN2,
                 ocorrencia_origem_codigo COLLATE Latin1_General_100_BIN2) posicao
    FROM datas c WHERE data_evidencia=data_mais_recente OR data_evidencia IS NULL
), selecao AS (
    SELECT t.*,CASE WHEN datadas<total THEN N'SEM_DATA_COMPROVADA'
                    WHEN primeiro_valor<>ultimo_valor THEN N'CONFLITO_EVIDENCIA'
                    WHEN atributo_codigo IN (N'NOME_COMPLETO',N'NOME_MAE') AND DATALENGTH(valor_original)>1000 THEN N'VALOR_INCOMPATIVEL'
                    WHEN atributo_codigo=N'DATA_NASCIMENTO' AND
                         (TRY_CONVERT(date,valor_original,23) IS NULL OR
                          CONVERT(nvarchar(10),TRY_CONVERT(date,valor_original,23),23)<>valor_original)
                         THEN N'VALOR_INCOMPATIVEL'
                    WHEN atributo_codigo=N'CPF' AND
                         (DATALENGTH(valor_original)<>22 OR identidade.fn_cpf_ancora_valido(CONVERT(char(11),valor_original))=0)
                         THEN N'VALOR_INCOMPATIVEL'
                    WHEN atributo_codigo=N'CPF' AND EXISTS(
                         SELECT 1 FROM identidade.cpf_ancora a
                         WHERE (a.cpf=t.valor_original COLLATE Latin1_General_100_BIN2 AND a.pessoa_uuid<>t.pessoa_uuid)
                            OR (a.pessoa_uuid=t.pessoa_uuid AND a.cpf<>t.valor_original COLLATE Latin1_General_100_BIN2))
                         THEN N'CONFLITO_REFERENCIA'
                    ELSE N'SELECIONADA' END estado
    FROM topo t WHERE posicao=1
)
SELECT pessoa_uuid,atributo_codigo,estado,classe_evidencia,
       CASE WHEN estado=N'SELECIONADA' THEN documento_evidencia_id END documento_evidencia_id,
       CASE WHEN estado=N'SELECIONADA' THEN modelo_documento_id END modelo_documento_id,
       CASE WHEN estado=N'SELECIONADA' THEN data_evidencia END data_evidencia,
       CASE WHEN estado=N'SELECIONADA' THEN valor_original END valor_original
FROM selecao;
GO
