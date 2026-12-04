-- Prova com as tabelas reais do catálogo, Silver e Gold na base sintética da suíte.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @uuid uniqueidentifier='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1',
        @obs bigint, @modelo bigint, @cpf char(11), @nasc date;
SELECT TOP(1) @obs=pessoa_observacao_id FROM identidade.fn_observacoes_resolvidas_por_uuid(@uuid)
ORDER BY pessoa_observacao_id;
SELECT @cpf=cpf,@nasc=data_nascimento FROM gold.pessoa WHERE pessoa_uuid=@uuid;
IF @obs IS NULL OR @cpf IS NULL OR @nasc IS NULL THROW 52400,'Fixture documental incompleta.',1;
INSERT ref.tipo_documento(tipo_documento_codigo,descricao) VALUES(N'P2_PROVA',N'Fixture P2');
INSERT ref.modelo_documento(tipo_documento_codigo,codigo,versao,descricao)
VALUES(N'P2_PROVA',N'P2_MODELO',1,N'Fixture P2');
SET @modelo=SCOPE_IDENTITY();
INSERT ref.modelo_documento_atributo(modelo_documento_id,atributo_codigo)
VALUES(@modelo,N'NOME_COMPLETO'),(@modelo,N'NOME_MAE'),(@modelo,N'CPF');
UPDATE ref.modelo_documento SET estado=N'PUBLICADO',publicado_em=SYSDATETIMEOFFSET() WHERE modelo_documento_id=@modelo;
INSERT silver.documento_evidencia_observacao(pessoa_observacao_id,modelo_documento_id,base_origem_codigo,
       ocorrencia_origem_codigo,classe_evidencia,data_evidencia,data_atendimento,status_validacao)
VALUES (@obs,@modelo,N'P2',N'doc-antigo',N'DOCUMENTO','2020-01-01','2026-01-01',N'VALIDO'),
       (@obs,@modelo,N'P2',N'doc-recente',N'DOCUMENTO','2024-01-01','2025-01-01',N'VALIDO'),
       (@obs,@modelo,N'P2',N'decl-antiga',N'AUTODECLARACAO','2022-01-01','2026-01-01',N'VALIDO'),
       (@obs,@modelo,N'P2',N'decl-recente',N'AUTODECLARACAO','2025-01-01','2025-01-01',N'VALIDO'),
       (@obs,@modelo,N'P2',N'doc-invalido',N'DOCUMENTO','2026-01-01','2026-01-01',N'INVALIDO');
INSERT silver.documento_evidencia_valor(documento_evidencia_id,modelo_documento_id,atributo_codigo,valor_original)
SELECT e.documento_evidencia_id,e.modelo_documento_id,v.campo,v.valor
FROM (VALUES (N'doc-antigo',N'NOME_COMPLETO',N'Nome Anterior'),
             (N'doc-recente',N'NOME_COMPLETO',N'Nome Documentado'),
             (N'decl-recente',N'NOME_COMPLETO',N'Nome Declarado'),
             (N'doc-invalido',N'NOME_COMPLETO',N'Nome Invalido'),
             (N'decl-antiga',N'NOME_MAE',N'Mae Anterior'),
             (N'decl-recente',N'NOME_MAE',N'Mae Declarada'),
             (N'doc-recente',N'CPF',N'39053344705')) v(ocorrencia,campo,valor)
JOIN silver.documento_evidencia_observacao e ON e.base_origem_codigo=N'P2' AND e.ocorrencia_origem_codigo=v.ocorrencia;
EXEC identidade.sp_recompor_gold_pessoa @uuid;
IF NOT EXISTS(SELECT 1 FROM gold.pessoa WHERE pessoa_uuid=@uuid AND nome_completo=N'Nome Documentado'
    AND nome_mae=N'Mae Declarada' AND cpf=@cpf AND data_nascimento=@nasc AND completude_nucleo=N'COMPLETO')
    THROW 52401,'Precedencia documental ou protecao de atributo falhou.',1;
IF NOT EXISTS(SELECT 1 FROM gold.vw_referencia_documental_por_atributo r JOIN silver.documento_evidencia_observacao e
    ON e.documento_evidencia_id=r.documento_evidencia_id WHERE r.pessoa_uuid=@uuid AND r.atributo_codigo=N'NOME_COMPLETO'
    AND r.modelo_documento_id=@modelo AND e.ocorrencia_origem_codigo=N'doc-recente')
    THROW 52402,'Proveniencia da referencia documental ausente.',1;
UPDATE silver.documento_evidencia_observacao SET data_evidencia='2024-01-01'
WHERE base_origem_codigo=N'P2' AND ocorrencia_origem_codigo=N'doc-antigo';
IF NOT EXISTS(SELECT 1 FROM gold.vw_referencia_documental_por_atributo WHERE pessoa_uuid=@uuid
    AND atributo_codigo=N'NOME_COMPLETO' AND estado=N'CONFLITO_EVIDENCIA' AND documento_evidencia_id IS NULL)
    THROW 52403,'Empate contraditorio promoveu um documento.',1;
UPDATE silver.documento_evidencia_observacao SET data_evidencia=NULL
WHERE base_origem_codigo=N'P2' AND ocorrencia_origem_codigo=N'doc-antigo';
IF NOT EXISTS(SELECT 1 FROM gold.vw_referencia_documental_por_atributo WHERE pessoa_uuid=@uuid
    AND atributo_codigo=N'NOME_COMPLETO' AND estado=N'SEM_DATA_COMPROVADA' AND documento_evidencia_id IS NULL)
    THROW 52404,'Data de atendimento substituiu data documental ausente.',1;
IF (SELECT COUNT(*) FROM silver.documento_evidencia_valor WHERE modelo_documento_id=@modelo)<>7
    THROW 52405,'Houve perda de historico na recomposicao.',1;
ROLLBACK;
