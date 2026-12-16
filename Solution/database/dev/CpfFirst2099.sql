-- #2099 disposable DEV only. Administrative installation never grants membership.
:ON ERROR EXIT
IF NOT EXISTS(SELECT 1 FROM sys.extended_properties WHERE class=0 AND name='Jornada.V9.DevAttempt')
 THROW 53020,'CPF2099_DISPOSABLE_REQUIRED',1;
DECLARE @attempt uniqueidentifier=(SELECT TRY_CONVERT(uniqueidentifier,CONVERT(nvarchar(36),value))
 FROM sys.extended_properties WHERE class=0 AND name='Jornada.V9.DevAttempt');
EXEC runner_dev.assert_attempt @attempt;
GO
IF DATABASE_PRINCIPAL_ID('cpf2099_reader') IS NULL CREATE ROLE cpf2099_reader;
GO
CREATE OR ALTER PROCEDURE runner_dev.check_cpf2099_grant @grant uniqueidentifier,@attempt uniqueidentifier,@winner binary(32) AS
BEGIN
 SET NOCOUNT ON;
 EXEC runner_dev.assert_attempt @attempt;
 IF COALESCE(IS_ROLEMEMBER('cpf2099_reader'),0)<>1 OR USER_NAME()='dbo'
  OR COALESCE(IS_ROLEMEMBER('db_owner'),1)<>0 OR COALESCE(IS_SRVROLEMEMBER('sysadmin'),1)<>0
  OR HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CONTROL')=1
  THROW 53021,'CPF2099_SEPARATE_READ_PRINCIPAL_REQUIRED',1;
 -- Only an already issued, exact Stock2097 model/configuration grant is read.
 -- No issuance, mutation, consumption or institutional DT-15 authority.
 SELECT g.configuration FROM runner_dev.threshold_grant g WITH(HOLDLOCK)
 JOIN runner_dev.stock2097_model m ON m.winner=g.winner AND m.attempt=g.attempt
 WHERE g.grant_id=@grant AND g.attempt=@attempt AND g.environment=DB_NAME() AND g.winner=@winner
  AND g.expires_at>SYSUTCDATETIME() AND g.revoked_at IS NULL AND g.consumed_at IS NULL;
END;
GO
IF OBJECT_ID('runner_dev.cpf2099_decision','U') IS NULL
 CREATE TABLE runner_dev.cpf2099_decision(
  decision_id bigint IDENTITY PRIMARY KEY,attempt uniqueidentifier NOT NULL,
  pessoa_observacao_id bigint NULL REFERENCES silver.pessoa_observacao(pessoa_observacao_id),
  grant_id uniqueidentifier NOT NULL REFERENCES runner_dev.threshold_grant(grant_id),
  winner binary(32) NOT NULL,configuration binary(32) NOT NULL,
  proposed_uuid uniqueidentifier NULL REFERENCES identidade.pessoa(pessoa_uuid),outcome nvarchar(120) NOT NULL,
  read_set_sha256 binary(32) NOT NULL,raw_evidence nvarchar(max) NOT NULL CHECK(ISJSON(raw_evidence)=1),
  elapsed_ms float NOT NULL CHECK(elapsed_ms>=0),recorded_at datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
GO
CREATE OR ALTER TRIGGER runner_dev.tr_cpf2099_evidence_immutable ON runner_dev.cpf2099_decision
 INSTEAD OF UPDATE,DELETE AS THROW 53022,'CPF2099_EVIDENCE_IMMUTABLE',1;
GO
DENY INSERT,UPDATE,DELETE ON runner_dev.threshold_grant TO cpf2099_reader;
DENY INSERT,UPDATE,DELETE ON runner_dev.stock2097_model TO cpf2099_reader;
DENY EXECUTE ON runner_dev.register_stock2097_model TO cpf2099_reader;
DENY EXECUTE ON runner_dev.issue_threshold_grant TO cpf2099_reader;
DENY EXECUTE ON runner_dev.issue_stock2097_grant TO cpf2099_reader;
DENY EXECUTE ON runner_dev.revoke_threshold_grant TO cpf2099_reader;
DENY EXECUTE ON runner_dev.consume_threshold_grant TO cpf2099_reader;
DENY EXECUTE ON runner_dev.publish_thresholds TO cpf2099_reader;
DENY EXECUTE ON runner_dev.publish_stock2097 TO cpf2099_reader;
DENY UPDATE,DELETE ON runner_dev.cpf2099_decision TO cpf2099_reader;
GRANT EXECUTE ON runner_dev.check_cpf2099_grant TO cpf2099_reader;
GRANT INSERT ON runner_dev.cpf2099_decision TO cpf2099_reader;
GO
