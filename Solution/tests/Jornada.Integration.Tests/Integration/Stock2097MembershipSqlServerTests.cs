using System.Text.RegularExpressions;
using Jornada.Linkage.Runner;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

[TestFixture, Category("Integration"), NonParallelizable]
public sealed class Stock2097MembershipSqlServerTests
{
    private string connection = null!;
    private string migration = null!;
    private string proposal = null!;

    [OneTimeSetUp]
    public async Task Prepare()
    {
        connection = Environment.GetEnvironmentVariable("JORNADA_TEST_SQL_CONNECTION")!;
        Assert.That(connection, Is.Not.Null.And.Not.Empty, "Disposable SQL connection is required; no skipped evidence.");
        Assert.That(new SqlConnectionStringBuilder(connection).InitialCatalog,
            Does.Contain("Test").IgnoreCase.Or.Contain("Dev").IgnoreCase);
        var root = new DirectoryInfo(AppContext.BaseDirectory);
        while (root is not null && !File.Exists(Path.Combine(root.FullName,"Solution/database/Jornada_Fase1.sql"))) root=root.Parent;
        Assert.That(root, Is.Not.Null);
        var database=Path.Combine(root!.FullName,"Solution/database");
        migration=await File.ReadAllTextAsync(Path.Combine(database,"migrations/20261214_V9_Estoque_Indefinida_2097.sql"));
        using var reader=new StreamReader(typeof(RunnerThresholdGrant).Assembly.GetManifestResourceStream("RunnerStock2097Proposal.sql")!);
        proposal=await reader.ReadToEndAsync();
        await using var db=new SqlConnection(connection);await db.OpenAsync();
        await SqlBatchRunner.ExecuteCanonicalSchemaAsync(db,database);
        await SqlBatchRunner.ExecuteFileAsync(db,Path.Combine(database,"migrations/20261113_V9_Operational_Frozen_Model_Conversion.sql"));
        await SqlBatchRunner.ExecuteFileAsync(db,Path.Combine(database,"Jornada_Seed_Dev.sql"));
    }

    private static string Guard(string source,string start,string reason)
    {
        var begin=source.IndexOf(start,StringComparison.Ordinal);
        Assert.That(begin,Is.GreaterThanOrEqualTo(0));
        var match=Regex.Match(source[begin..],@"THROW\s+\d+,'"+reason+@"',1;");
        Assert.That(match.Success,Is.True);
        return source.Substring(begin,match.Index+match.Length);
    }

    private async Task<int> Execute(string setup,string guard)
    {
        await using var db=new SqlConnection(connection);await db.OpenAsync();
        await using var command=new SqlCommand(setup+"\nBEGIN TRY\n"+guard+
            "\nSELECT 0; END TRY BEGIN CATCH SELECT ERROR_NUMBER(); END CATCH;",db);
        return Convert.ToInt32(await command.ExecuteScalarAsync(),System.Globalization.CultureInfo.InvariantCulture);
    }

    private const string Membership = """
        DECLARE @run_id uniqueidentifier=(SELECT TOP(1) linkage_run_id FROM identidade.linkage_run_item
          GROUP BY linkage_run_id HAVING COUNT_BIG(*)>1);
        IF @run_id IS NULL THROW 53074,'STOCK2097_ENGINEERING_FIXTURE',1;
        SELECT TOP(1) pessoa_observacao_id INTO #runner_members
          FROM identidade.linkage_run_item WHERE linkage_run_id=@run_id;
        SELECT pessoa_observacao_id id,NEWID() [group] INTO #stock2097_member
          FROM identidade.linkage_run_item WHERE linkage_run_id=@run_id;
        CREATE TABLE #stock2097_edge(a bigint,b bigint);
        CREATE TABLE #stock2097_pair(source bigint,target bigint,posterior decimal(38,28));
        """;

    [Test]
    public async Task Frozen_run_membership_is_not_the_current_version_subset_and_missing_extra_or_invalid_rows_fail_closed()
    {
        var guard=Guard(migration," IF EXISTS(SELECT pessoa_observacao_id FROM identidade.linkage_run_item","STOCK2097_CENSUS_MEMBERSHIP");
        Assert.That(await Execute(Membership,guard),Is.Zero);
        // Exact historical predicate: this legitimately complete run was rejected.
        const string historical="""
            IF EXISTS(SELECT pessoa_observacao_id FROM #runner_members EXCEPT SELECT id FROM #stock2097_member)
             OR EXISTS(SELECT id FROM #stock2097_member EXCEPT SELECT pessoa_observacao_id FROM #runner_members)
             THROW 52971,'STOCK2097_CENSUS_MEMBERSHIP',1;
            """;
        Assert.That(await Execute(Membership,historical),Is.EqualTo(52971));
        foreach (var corruption in new[] {
            "DELETE TOP(1) FROM #stock2097_member;",
            "INSERT #stock2097_member VALUES(-1,NEWID());",
            "UPDATE TOP(1) #stock2097_member SET [group]=NULL;",
            "INSERT #stock2097_edge VALUES(1,1);",
            "INSERT #stock2097_pair VALUES(1,2,0.99);" })
            Assert.That(await Execute(Membership+corruption,guard),Is.EqualTo(53073),corruption);
    }

    [Test]
    public async Task Proposal_and_parameter_guards_have_distinct_sanitized_codes()
    {
        var member=Guard(proposal,"IF (SELECT COUNT_BIG(*) FROM #stock2097_proposal)","STOCK2097_PROPOSAL_MEMBERSHIP");
        Assert.That(await Execute("CREATE TABLE #stock2097_proposal(id bigint); DECLARE @stock_witness nvarchar(max)=N'[{}]';",member),Is.EqualTo(53071));
        Assert.That(await Execute("CREATE TABLE #stock2097_proposal(id bigint); INSERT #stock2097_proposal VALUES(1); DECLARE @stock_witness nvarchar(max)=N'[{}]';",member),Is.Zero);
        var parameters=Guard(migration," IF @lower<>","STOCK2097_FROZEN_PARAMETERS");
        const string setup="DECLARE @lower decimal(38,28)=.05,@upper decimal(38,28)=.95,@minimum decimal(38,28)=.99,@cap int=16,@json varchar(max)='{\"schema\":\"V9_STOCK_INDEFINIDA_2097_D1_D4_D8_V2\"}';";
        Assert.That(await Execute(setup,parameters),Is.Zero);
        foreach(var corruption in new[]{"SET @lower=.01;","SET @upper=.94;","SET @minimum=.98;","SET @cap=NULL;","SET @json='{}';"})
            Assert.That(await Execute(setup+corruption,parameters),Is.EqualTo(53072));
    }

    [Test]
    public async Task D8_relational_foundation_requires_current_published_ledger_model_and_creation_reason()
    {
        // Temporary relational fixture only: never publication or an alternative
        // authorization path. Execute the SAME query builders as the reader.
        static string Tables(string sql) => sql
            .Replace("identidade.pessoa_origem_progressiva_evento","#d8_event",StringComparison.Ordinal)
            .Replace("identidade.linkage_resultado","#d8_result",StringComparison.Ordinal)
            .Replace("identidade.linkage_run","#d8_run",StringComparison.Ordinal)
            .Replace("identidade.modelo_linkage_v9_operacional","#d8_model",StringComparison.Ordinal)
            .Replace("silver.pessoa_observacao","#d8_observation",StringComparison.Ordinal);
        const string setup="""
            DECLARE @person uniqueidentifier='11111111-1111-4111-8111-111111111111',
              @model uniqueidentifier=NEWID(),@run uniqueidentifier=NEWID();
            DECLARE @payload varbinary(max)=CONVERT(varbinary(max),'{"UnpublishedTermPolicy":2}');
            DECLARE @stock2097_winner varchar(64)=LOWER(CONVERT(varchar(64),HASHBYTES('SHA2_256',@payload),2));
            DECLARE @universe nvarchar(100)=CONCAT('V9_SNAPSHOT_SHA256:',UPPER(@stock2097_winner));
            SELECT @model modelo_id,@stock2097_winner winner_snapshot_sha256,@payload payload_fitted INTO #d8_model;
            SELECT @person pessoa_uuid,@person canonical_uuid,CAST('REFERENCIA' AS varchar(30)) estado,
              CAST(2 AS bigint) pessoa_origem_id,CAST(1 AS bigint) versao,
              CAST('22222222-2222-4222-8222-222222222222' AS uniqueidentifier) initial_uuid INTO #d8_origin;
            SELECT @run linkage_run_id,@model modelo_id,9 modelo_versao,CAST('PUBLICADO' AS varchar(30)) status,
              SYSDATETIMEOFFSET() publicado_em,1 avaliados,1 registros_elegiveis INTO #d8_run;
            SELECT CAST(17 AS bigint) pessoa_observacao_id,CAST(2 AS bigint) pessoa_origem_id INTO #d8_observation;
            SELECT @run linkage_run_id,@model modelo_id,9 modelo_versao,CAST(17 AS bigint) pessoa_observacao_id,
              CAST(2 AS bigint) pessoa_origem_id_publicado,CAST(1 AS bigint) progressiva_versao,
              CAST('NOVA_IDENTIDADE' AS nvarchar(30)) resultado_publicacao,CAST('RESOLVIDO' AS nvarchar(30)) status_publicacao,
              CAST('NOVA_IDENTIDADE_ESTOQUE_2097_GRUPO_COESO' AS nvarchar(120)) motivo_publicacao,
              CAST('RUNNER_STOCK2097_DEV' AS nvarchar(80)) politica_publicacao_versao,
              @person pessoa_uuid_publicado,CAST(NULL AS datetimeoffset) publicado_em,
              CAST('NAO_RESOLVIDO' AS nvarchar(30)) status,CAST(NULL AS uniqueidentifier) pessoa_uuid_resolvido,
              @universe universo_referencia INTO #d8_result;
            SELECT @run linkage_run_id,CAST(2 AS bigint) pessoa_origem_id,CAST(1 AS bigint) versao,
              CAST('RESOLUCAO' AS nvarchar(30)) tipo,CAST('REFERENCIA' AS nvarchar(30)) estado,
              CAST('NOVA_IDENTIDADE' AS nvarchar(30)) resultado,1 completo,@person canonical_uuid,
              CAST(NULL AS uniqueidentifier) target_uuid,CAST('RUNNER_STOCK2097_DEV' AS nvarchar(80)) politica_versao,
              @universe universo_referencia,CONCAT('LINKAGE_RUN:',CONVERT(nvarchar(36),@run),':OBS:17') evidencia_referencia INTO #d8_event;
            UPDATE #d8_result SET publicado_em=SYSDATETIMEOFFSET();
            """;
        string Query(bool enabled) => Tables(V9ControlledDevSecureOriginReader.StockFoundationModelSql(enabled))+
            " SELECT "+Tables(V9ControlledDevSecureOriginReader.StockFoundationSql(enabled))+" FROM #d8_origin f;";
        Assert.That(await Execute(setup,Query(true)),Is.EqualTo(1),"D2 non-leader is a foundation with all witnesses.");
        Assert.That(await Execute(setup+"UPDATE #d8_result SET motivo_publicacao='NOVA_IDENTIDADE_ESTOQUE_2097_ISOLADO';",Query(true)),Is.EqualTo(1));
        Assert.That(await Execute(setup,Query(false)),Is.Zero,"Feature OFF/reference remains unchanged.");
        foreach(var corruption in new[]{"DELETE #d8_event;","UPDATE #d8_event SET versao=0;",
            "UPDATE #d8_run SET status='EXECUTANDO';","UPDATE #d8_run SET avaliados=0;",
            "UPDATE #d8_result SET motivo_publicacao='ASSOCIACAO_EXISTENTE';",
            "UPDATE #d8_result SET publicado_em=NULL;","UPDATE #d8_result SET pessoa_origem_id_publicado=3;",
            "UPDATE #d8_origin SET canonical_uuid=NEWID();","UPDATE #d8_event SET evidencia_referencia='FORGED';",
            "UPDATE #d8_model SET payload_fitted=0x00;"})
            Assert.That(await Execute(setup+corruption,Query(true)),Is.Zero,corruption);
    }

    [Test]
    public async Task D8_complete_reader_compiles_with_the_canonical_schema_and_wrong_model_never_grants_foundation()
    {
        await using var db=new SqlConnection(connection);await db.OpenAsync();
        await using(var command=new SqlCommand("ALTER DATABASE CURRENT SET ALLOW_SNAPSHOT_ISOLATION ON;",db))
            await command.ExecuteNonQueryAsync();
        Guid person;
        await using(var command=new SqlCommand("SELECT TOP(1) pessoa_uuid FROM gold.pessoa ORDER BY pessoa_uuid;",db))
            person=(Guid)(await command.ExecuteScalarAsync())!;
        await using var snapshot=(SqlTransaction)await db.BeginTransactionAsync(System.Data.IsolationLevel.Snapshot);
        var ordinary=await V9ControlledDevSecureOriginReader.ReadAsync(db,snapshot,[person],default,true);
        var experimental=await V9ControlledDevSecureOriginReader.ReadAsync(db,snapshot,[person],default,true,new string('a',64));
        Assert.That(experimental[person],Has.Count.EqualTo(ordinary[person].Count));
        Assert.That(experimental[person].All(o=>!o.HasPublishedStockCreationFoundation),Is.True);
        Assert.That(experimental[person].Select(o=>V9ControlledDevSecureEvidenceScore.IsSecureOrigin(o)),
            Is.EqualTo(ordinary[person].Select(o=>V9ControlledDevSecureEvidenceScore.IsSecureOrigin(o))));
        await snapshot.RollbackAsync();
    }

    [TestCase(53071,"STOCK2097_PROPOSAL_MEMBERSHIP")]
    [TestCase(53072,"STOCK2097_FROZEN_PARAMETERS")]
    [TestCase(53073,"STOCK2097_CENSUS_MEMBERSHIP")]
    public async Task Distinct_SQL_site_is_preserved_by_the_sanitized_diagnostic(int code,string guard)
    {
        await using var db=new SqlConnection(connection);await db.OpenAsync();
        // Both values are fixed TestCase constants, never data from SQL rows.
        await using var command=new SqlCommand($"THROW {code},'{guard}',1;",db);
        Func<Task> fail=async()=>{await command.ExecuteNonQueryAsync();};
        var error=Assert.ThrowsAsync<SqlException>(fail);
        var receipt=ThresholdCutDiagnostics.Describe(4,5,10,"publish-threshold-proposal",error,false);
        Assert.That(receipt.SqlNumber,Is.EqualTo(code));
        Assert.That(receipt.Guard,Is.EqualTo(guard));
        Assert.That(receipt.Code,Is.EqualTo("GUARD_REJECTED"));
        Assert.That(receipt.Phase,Is.EqualTo("publish-threshold-proposal"));
    }

    [Test]
    public async Task Noncurrent_creation_is_pruned_as_a_whole_group_without_removing_unrelated_current_group()
    {
        var start=proposal.IndexOf("DECLARE @stock_removed",StringComparison.Ordinal);
        var end=proposal.IndexOf("-- The controlled publisher",start,StringComparison.Ordinal);
        var loop=proposal[start..end].Replace("identidade.fn_vigencia_publicacao_linkage(@run_id)",
            "#test_vigencia",StringComparison.Ordinal);
        // Only the validity relation is supplied as a temporary fixture. The
        // executed loop is the embedded publisher code, not a parallel policy.
        const string setup="""
            DECLARE @run_id uniqueidentifier=NEWID(),@a uniqueidentifier=NEWID(),@b uniqueidentifier=NEWID();
            CREATE TABLE #runner_members(pessoa_observacao_id bigint,pessoa_origem_id bigint);
            INSERT #runner_members VALUES(10,-1),(20,-2),(100,-3);
            CREATE TABLE #test_vigencia(pessoa_origem_id bigint,estado varchar(30));
            INSERT #test_vigencia VALUES(-1,'VIGENTE_NO_RUN'),(-2,'VIGENTE_NO_RUN'),(-3,'VIGENTE_NO_RUN');
            CREATE TABLE #stock2097_proposal(id bigint,pessoa_origem_id bigint,[group] uniqueidentifier,
                destination_uuid uniqueidentifier,kind varchar(40));
            INSERT #stock2097_proposal VALUES(10,-1,@a,@a,'ESTOQUE_2097_GRUPO_COESO'),
                (20,-2,@a,@a,'ESTOQUE_2097_GRUPO_COESO'),(99,-3,@b,@b,'ESTOQUE_2097_GRUPO_COESO'),
                (100,-3,@b,@b,'ESTOQUE_2097_GRUPO_COESO');
            """;
        Assert.That(await Execute(setup,loop+"SELECT COUNT(*) FROM #stock2097_proposal;"),Is.EqualTo(2));
        Assert.That(await Execute(setup+"UPDATE #runner_members SET pessoa_observacao_id=99 WHERE pessoa_origem_id=-3;",
            loop+"SELECT COUNT(*) FROM #stock2097_proposal;"),Is.EqualTo(2));
        Assert.That(await Execute(setup+"INSERT #runner_members VALUES(99,-3);",
            loop+"SELECT COUNT(*) FROM #stock2097_proposal;"),Is.EqualTo(4));
    }
}
