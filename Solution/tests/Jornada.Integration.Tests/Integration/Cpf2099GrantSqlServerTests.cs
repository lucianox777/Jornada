using System.Security.Cryptography;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

/// <summary>Relational authorization fixture, not a #38/model publication proof.</summary>
[TestFixture, Category("Integration"), NonParallelizable]
public sealed class Cpf2099GrantSqlServerTests
{
    private string admin = null!;
    private string consumer = null!;
    private string database = null!;
    private string login = null!;
    private readonly Guid grant = Guid.NewGuid();
    private readonly Guid attempt = Guid.NewGuid();
    private readonly byte[] winner = SHA256.HashData("CPF2099_RELATIONAL_TEST_ONLY"u8);
    private readonly byte[] configuration = SHA256.HashData("CPF2099_CONFIGURATION_TEST_ONLY"u8);

    [OneTimeSetUp]
    public async Task Prepare()
    {
        var source = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION");
        Assert.That(source, Is.Not.Null.And.Not.Empty, "Disposable CI SQL required; no skipped proof.");
        var builder = new SqlConnectionStringBuilder(source!) { InitialCatalog = "master", Pooling = false };
        admin = builder.ConnectionString;
        database = "JornadaV9Dev_"+attempt.ToString("N");
        login = "cpf2099_"+Guid.NewGuid().ToString("N");
        await using (var db = new SqlConnection(admin))
        {
            await db.OpenAsync();
            await using var create = new SqlCommand($"CREATE DATABASE [{database}]; ALTER DATABASE [{database}] SET ALLOW_SNAPSHOT_ISOLATION ON;",db);
            await create.ExecuteNonQueryAsync();
            // Server-generated random credential is never returned to the client.
            // Login is disabled: exercise its real SQL token via EXECUTE AS,
            // without creating another usable CI secret or exporting it to TRX.
            create.CommandText = "DECLARE @secret nvarchar(128)=CONVERT(varchar(96),CRYPT_GEN_RANDOM(48),2)+N'!q2'; DECLARE @sql nvarchar(max)=N'CREATE LOGIN '+QUOTENAME(@login)+N' WITH PASSWORD='+QUOTENAME(@secret,NCHAR(39))+N'; ALTER LOGIN '+QUOTENAME(@login)+N' DISABLE;'; EXEC sys.sp_executesql @sql;";
            create.Parameters.AddWithValue("@login",login);
            await create.ExecuteNonQueryAsync();
        }
        builder.InitialCatalog=database;
        await using (var db = new SqlConnection(builder.ConnectionString))
        {
            await db.OpenAsync();
            var root = new DirectoryInfo(AppContext.BaseDirectory);
            while(root is not null && !File.Exists(Path.Combine(root.FullName,"Solution/database/Jornada_Fase1.sql"))) root=root.Parent;
            Assert.That(root,Is.Not.Null);
            var directory=Path.Combine(root!.FullName,"Solution/database");
            await SqlBatchRunner.ExecuteCanonicalSchemaAsync(db,directory);
            await using var scope=new SqlCommand("""
                EXEC sys.sp_addextendedproperty @name=N'Jornada.EnvironmentProfile',@value=N'Development';
                EXEC sys.sp_addextendedproperty @name=N'Jornada.V9.DevAttempt',@value=@attempt;
                """,db);
            scope.Parameters.AddWithValue("@attempt",attempt.ToString("D"));await scope.ExecuteNonQueryAsync();
            await SqlBatchRunner.ExecuteFailClosedSqlCmdFileAsync(db,Path.Combine(directory,"dev/RunnerThresholdGrant.sql"));
            await SqlBatchRunner.ExecuteFailClosedSqlCmdFileAsync(db,Path.Combine(directory,"dev/CpfFirst2099.sql"));
            // Administrative RELATIONAL fixture only. Does not claim that fake
            // bytes passed registration, loader, 51957 or scientific verification.
            await using var fixture=new SqlCommand($$"""
                CREATE USER [{{login}}] FOR LOGIN [{{login}}];
                ALTER ROLE cpf2099_reader ADD MEMBER [{{login}}];
                DECLARE @model uniqueidentifier=NEWID();
                INSERT identidade.modelo_linkage(modelo_id,versao,status,algoritmo_versao,normalizacao_versao,
                  deduplicacao_metodo,base_referencia,gerado_em)
                VALUES(@model,9,N'RASCUNHO',N'RELATIONAL_TEST',N'IDENTITY_NORMALIZATION_V1',N'TEST',N'TEST',SYSDATETIMEOFFSET());
                INSERT runner_dev.stock2097_model(attempt,winner,parent,model_id,registered_by,registered_at)
                VALUES(@attempt,@winner,0x6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee,@model,ORIGINAL_LOGIN(),SYSUTCDATETIME());
                INSERT runner_dev.threshold_grant(grant_id,attempt,environment,winner,configuration,issued_by,issued_at,expires_at)
                VALUES(@grant,@attempt,DB_NAME(),@winner,@configuration,ORIGINAL_LOGIN(),SYSUTCDATETIME(),DATEADD(hour,1,SYSUTCDATETIME()));
                """,db);
            fixture.Parameters.AddWithValue("@attempt",attempt);fixture.Parameters.AddWithValue("@grant",grant);
            fixture.Parameters.AddWithValue("@winner",winner);fixture.Parameters.AddWithValue("@configuration",configuration);
            await fixture.ExecuteNonQueryAsync();
        }
        consumer=builder.ConnectionString;
    }

    private async Task<object?> Read(Guid requestedAttempt,byte[] requestedWinner)
    {
        await using var db=new SqlConnection(consumer);await db.OpenAsync();
        await using var cmd=new SqlCommand($"EXECUTE AS LOGIN=N'{login}'; EXEC runner_dev.check_cpf2099_grant @grant,@attempt,@winner; REVERT;",db);
        cmd.Parameters.AddWithValue("@grant",grant);cmd.Parameters.AddWithValue("@attempt",requestedAttempt);
        cmd.Parameters.AddWithValue("@winner",requestedWinner);return await cmd.ExecuteScalarAsync();
    }

    [Test]
    public async Task Reader_cannot_issue_consume_revoke_mutate_or_publish_and_does_not_consume_on_read()
    {
        Assert.That(await Read(attempt,winner),Is.EqualTo(configuration));
        Assert.That(await Read(attempt,winner),Is.EqualTo(configuration));
        await using var db=new SqlConnection(consumer);await db.OpenAsync();
        await using var permissions=new SqlCommand($$"""
            EXECUTE AS LOGIN=N'{{login}}';
            SELECT COALESCE(HAS_PERMS_BY_NAME('runner_dev.issue_threshold_grant','OBJECT','EXECUTE'),0)
             +COALESCE(HAS_PERMS_BY_NAME('runner_dev.issue_stock2097_grant','OBJECT','EXECUTE'),0)
             +COALESCE(HAS_PERMS_BY_NAME('runner_dev.consume_threshold_grant','OBJECT','EXECUTE'),0)
             +COALESCE(HAS_PERMS_BY_NAME('runner_dev.revoke_threshold_grant','OBJECT','EXECUTE'),0)
             +COALESCE(HAS_PERMS_BY_NAME('runner_dev.publish_stock2097','OBJECT','EXECUTE'),0)
             +COALESCE(HAS_PERMS_BY_NAME('runner_dev.threshold_grant','OBJECT','UPDATE'),0)
             +COALESCE(HAS_PERMS_BY_NAME('runner_dev.stock2097_model','OBJECT','UPDATE'),0)
             +COALESCE(HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CONTROL'),0)
             +COALESCE(IS_ROLEMEMBER('runner_threshold_consumer'),0);
            REVERT;
            """,db);
        Assert.That(await permissions.ExecuteScalarAsync(),Is.EqualTo(0));
        Assert.That(await Read(attempt,SHA256.HashData("WRONG_WINNER"u8)),Is.Null);
        var error=Assert.ThrowsAsync<SqlException>((Func<Task>)(async()=> { await Read(Guid.NewGuid(),winner); }));
        Assert.That(error!.Number,Is.EqualTo(52980));
    }

    [Test]
    public async Task Revocation_expiration_and_consumption_fail_closed_and_evidence_is_transactional_immutable()
    {
        var builder=new SqlConnectionStringBuilder(admin){InitialCatalog=database};
        await using var db=new SqlConnection(builder.ConnectionString);await db.OpenAsync();
        await using var cmd=new SqlCommand("UPDATE runner_dev.threshold_grant SET revoked_at=SYSUTCDATETIME(),revoked_by=N'TEST' WHERE grant_id=@grant;",db);
        cmd.Parameters.AddWithValue("@grant",grant);
        try
        {
            await cmd.ExecuteNonQueryAsync();Assert.That(await Read(attempt,winner),Is.Null);
            // Write a self-consistent expired interval atomically.
            cmd.CommandText="UPDATE runner_dev.threshold_grant SET revoked_at=NULL,revoked_by=NULL,issued_at=DATEADD(day,-2,SYSUTCDATETIME()),expires_at=DATEADD(day,-1,SYSUTCDATETIME()) WHERE grant_id=@grant;";
            await cmd.ExecuteNonQueryAsync();Assert.That(await Read(attempt,winner),Is.Null);
            cmd.CommandText="UPDATE runner_dev.threshold_grant SET expires_at=DATEADD(hour,1,SYSUTCDATETIME()),consumed_at=SYSUTCDATETIME() WHERE grant_id=@grant;";
            await cmd.ExecuteNonQueryAsync();Assert.That(await Read(attempt,winner),Is.Null);
        }
        finally
        {
            cmd.CommandText="UPDATE runner_dev.threshold_grant SET revoked_at=NULL,revoked_by=NULL,consumed_at=NULL,expires_at=DATEADD(hour,1,SYSUTCDATETIME()) WHERE grant_id=@grant;";
            await cmd.ExecuteNonQueryAsync();
        }
        await using(var tx=(SqlTransaction)await db.BeginTransactionAsync())
        {
            await using var insert=new SqlCommand("""
                INSERT runner_dev.cpf2099_decision(attempt,grant_id,winner,configuration,outcome,read_set_sha256,raw_evidence,elapsed_ms)
                SELECT attempt,grant_id,winner,configuration,N'TEST',HASHBYTES('SHA2_256',N'TEST'),N'{}',1
                FROM runner_dev.threshold_grant WHERE grant_id=@grant;
                """,db,tx);insert.Parameters.AddWithValue("@grant",grant);
            Assert.That(await insert.ExecuteNonQueryAsync(),Is.EqualTo(1));await tx.RollbackAsync();
        }
        cmd.CommandText="SELECT COUNT(*) FROM runner_dev.cpf2099_decision;";
        Assert.That(await cmd.ExecuteScalarAsync(),Is.EqualTo(0));
        cmd.CommandText="""
            INSERT runner_dev.cpf2099_decision(attempt,grant_id,winner,configuration,outcome,read_set_sha256,raw_evidence,elapsed_ms)
            SELECT attempt,grant_id,winner,configuration,N'TEST',HASHBYTES('SHA2_256',N'TEST'),N'{}',1
            FROM runner_dev.threshold_grant WHERE grant_id=@grant;
            """;await cmd.ExecuteNonQueryAsync();
        cmd.CommandText="UPDATE runner_dev.cpf2099_decision SET outcome=N'CHANGED';";
        var immutable=Assert.ThrowsAsync<SqlException>((Func<Task>)(async()=> { await cmd.ExecuteNonQueryAsync(); }));
        Assert.That(immutable!.Number,Is.EqualTo(53022));
    }

    [OneTimeTearDown]
    public async Task Cleanup()
    {
        if(string.IsNullOrEmpty(admin))return;
        await using var db=new SqlConnection(admin);await db.OpenAsync();
        await using var command=new SqlCommand($"IF DB_ID(N'{database}') IS NOT NULL BEGIN ALTER DATABASE [{database}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE [{database}]; END; IF SUSER_ID(N'{login}') IS NOT NULL DROP LOGIN [{login}];",db);
        await command.ExecuteNonQueryAsync();
    }
}
