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

-- A second actual delivery for the same source and functional date.
-- The later admission is the sole native A7 representative.
BEGIN TRANSACTION;
DECLARE @delivery uniqueidentifier=NEWID(),@lot uniqueidentifier=NEWID();
INSERT ingestao.entrega(entrega_id,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,idempotency_key,
    payload_sha256,bytes_recebidos,status,data_referencia,recebido_em,ultima_atualizacao)
SELECT @delivery,gestor_id,sistema_origem_id,gestor_pessoa_versao_id,'lower38-second',REPLICATE('b',64),
    bytes_recebidos,status,data_referencia,DATEADD(MINUTE,1,recebido_em),DATEADD(MINUTE,1,ultima_atualizacao)
FROM ingestao.entrega WHERE entrega_id='10000000-0000-4000-8000-000000000001';
INSERT ingestao.lote(lote_id,entrega_id,lote_seq,lote_total,qtd_pessoas,qtd_registros,status,criado_em,atualizado_em)
SELECT @lot,@delivery,1,1,1,0,status,DATEADD(MINUTE,1,criado_em),DATEADD(MINUTE,1,atualizado_em)
FROM ingestao.lote WHERE lote_id='10000000-0000-4000-8000-000000000002';
INSERT silver.pessoa_observacao(pessoa_origem_id,lote_id,gestor_id,codigo_pessoa_origem,id_pessoa_entrega,
    versao_interna,conteudo_hash,cpf_ausente_motivo,nome_completo,nome_cmp,data_nascimento,nome_mae,nome_mae_cmp,source_as_of)
SELECT pessoa_origem_id,@lot,gestor_id,codigo_pessoa_origem,id_pessoa_entrega,2,REPLICATE('b',64),cpf_ausente_motivo,
    nome_completo,nome_cmp,data_nascimento,nome_mae,nome_mae_cmp,source_as_of
FROM silver.pessoa_observacao WHERE codigo_pessoa_origem='LOWER38-PROBE' AND versao_interna=1;
INSERT silver.pessoa_confirmacao_cadastral(item_processado_id,pessoa_origem_id,pessoa_observacao_id,lote_id,
    codigo_entrega,conteudo_hash,data_referencia,recebido_em,ordinal_admissao)
SELECT 900002,o.pessoa_origem_id,o.pessoa_observacao_id,@lot,o.id_pessoa_entrega,o.conteudo_hash,o.source_as_of,e.recebido_em,2
FROM silver.pessoa_observacao o JOIN ingestao.entrega e ON e.entrega_id=@delivery WHERE o.lote_id=@lot;
COMMIT;
