-- Disposable engineering fixture. Exercise the private consume primitive as setup principal
-- and separately prove that neither application role can call it directly.
DECLARE @a uniqueidentifier=CONVERT(uniqueidentifier,'$(Attempt)'), @g uniqueidentifier,
 @run uniqueidentifier=NEWID(), @model uniqueidentifier=NEWID(),@end datetime2=DATEADD(hour,1,SYSUTCDATETIME()),
 @winner binary(32)=0x6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee,
 @digest binary(32)=HASHBYTES('SHA2_256','synthetic engineering configuration');
INSERT identidade.modelo_linkage(modelo_id,versao,status,algoritmo_versao,normalizacao_versao,deduplicacao_metodo,base_referencia,snapshot_referencia,gerado_em)
VALUES(@model,9,'RASCUNHO','CONTROL','CONTROL','V9_DEV_E2E_DISPOSABLE','CONTROL','CONTROL',SYSDATETIMEOFFSET());
INSERT identidade.linkage_run(linkage_run_id,modelo_id,modelo_versao,tipo_run,status,limite_solicitado,escopo_json,
 batch_size,max_parallelism,pessoa_observacao_id_high_watermark,registros_elegiveis,avaliados,resolvidos,nao_resolvidos,
 conflitos,sem_candidato_no_bloco,solicitado_por,motivo,correlation_id,iniciado_em)
VALUES(@run,@model,9,'INCREMENTAL','EXECUTANDO',1,'{}',1,1,1,1,1,0,1,0,0,'CONTROL','CONTROL',NEWID(),SYSDATETIMEOFFSET());
CREATE USER operator_fixture WITHOUT LOGIN;
CREATE USER runner_fixture WITHOUT LOGIN;
ALTER ROLE runner_threshold_operator ADD MEMBER operator_fixture;
ALTER ROLE runner_threshold_consumer ADD MEMBER runner_fixture;
EXECUTE AS USER='operator_fixture';
EXEC runner_dev.issue_threshold_grant @a,@digest,@end,@g OUTPUT;
REVERT;
EXECUTE AS USER='runner_fixture';
IF HAS_PERMS_BY_NAME('runner_dev.issue_threshold_grant','OBJECT','EXECUTE')<>0
 OR HAS_PERMS_BY_NAME('runner_dev.revoke_threshold_grant','OBJECT','EXECUTE')<>0
 OR HAS_PERMS_BY_NAME('runner_dev.consume_threshold_grant','OBJECT','EXECUTE')<>0
 OR HAS_PERMS_BY_NAME('runner_dev.threshold_grant','OBJECT','UPDATE')<>0 THROW 51111,'Runner privileges',1;
REVERT;
BEGIN TRAN;
EXEC runner_dev.consume_threshold_grant @g,@a,@winner,@digest,@run;
ROLLBACK;
IF EXISTS(SELECT 1 FROM runner_dev.threshold_grant WHERE grant_id=@g AND consumed_at IS NOT NULL)
 THROW 51111,'Grant did not roll back',1;
BEGIN TRAN;
EXEC runner_dev.consume_threshold_grant @g,@a,@winner,@digest,@run;
COMMIT;
BEGIN TRY
 BEGIN TRAN;
 EXEC runner_dev.consume_threshold_grant @g,@a,@winner,@digest,@run;
 THROW 51111,'Grant was reused',1;
END TRY
BEGIN CATCH
 IF @@TRANCOUNT>0 ROLLBACK;
 IF ERROR_NUMBER()<>52982 THROW;
END CATCH;
EXECUTE AS USER='operator_fixture';
EXEC runner_dev.issue_threshold_grant @a,@digest,@end,@g OUTPUT;
EXEC runner_dev.revoke_threshold_grant @g;
REVERT;
BEGIN TRY
 BEGIN TRAN;
 EXEC runner_dev.consume_threshold_grant @g,@a,@winner,@digest,@run;
 THROW 51111,'Revoked grant accepted',1;
END TRY
BEGIN CATCH
 IF @@TRANCOUNT>0 ROLLBACK;
 IF ERROR_NUMBER()<>52982 THROW;
END CATCH;
