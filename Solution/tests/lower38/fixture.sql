-- Build one additional unanchored source from the disposable demonstration catalog.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @key nvarchar(32)=N'LOWER38-PROBE', @origin bigint, @obs bigint;
INSERT silver.pessoa_origem(sistema_origem_id,codigo_pessoa_origem,base_pessoa_origem_id)
SELECT sistema_origem_id,@key,base_pessoa_origem_id FROM silver.pessoa_origem WHERE codigo_pessoa_origem='SMS001';
SET @origin=SCOPE_IDENTITY();
INSERT silver.pessoa_observacao(pessoa_origem_id,lote_id,gestor_id,codigo_pessoa_origem,id_pessoa_entrega,
    versao_interna,conteudo_hash,cpf_ausente_motivo,nome_completo,nome_cmp,data_nascimento,nome_mae,nome_mae_cmp,source_as_of)
SELECT @origin,lote_id,gestor_id,@key,@key,1,REPLICATE('a',64),'SEM_CPF',
       N'Pessoa Sintetica',N'PESSOA SINTETICA','1982-04-10',N'Mae Sintetica',N'MAE SINTETICA',source_as_of
FROM silver.pessoa_observacao WHERE codigo_pessoa_origem='SMS001';
SET @obs=SCOPE_IDENTITY();
INSERT silver.pessoa_confirmacao_cadastral(item_processado_id,pessoa_origem_id,pessoa_observacao_id,lote_id,
    codigo_entrega,conteudo_hash,data_referencia,recebido_em,ordinal_admissao)
SELECT 900001,@origin,@obs,o.lote_id,@key,o.conteudo_hash,o.source_as_of,e.recebido_em,1
FROM silver.pessoa_observacao o JOIN ingestao.lote l ON l.lote_id=o.lote_id JOIN ingestao.entrega e ON e.entrega_id=l.entrega_id
WHERE o.pessoa_observacao_id=@obs;
EXEC identidade.sp_assegurar_origem_progressiva @pessoa_origem_id=@origin;
COMMIT;
