using System.Text.Json;
using NUnit.Framework;

namespace Jornada.Tests.Integration;

[TestFixture]
[Category("Integration")]
public sealed class ThresholdCutDiagnosticsTests
{
    [TestCase(16, 16, true)]
    [TestCase(17, 16, false)]
    [TestCase(32, 32, true)]
    [TestCase(33, 32, false)]
    public void Diagnostic_cut_limit_is_explicit_and_preserves_historical_boundary(int cut, int maximum, bool accepted)
    {
        var path = Path.GetTempFileName();
        File.Delete(path);
        try
        {
            using var journal = new ThresholdCutDiagnostics(path, 4, cut, maximumCut: maximum);
            Assert.That(journal.Unavailable, Is.EqualTo(!accepted));
            Assert.That(File.Exists(path), Is.EqualTo(accepted));
        }
        finally { File.Delete(path); }
    }

    [TestCase("RUNNER_V9_CPF_REVIEW_ORIGIN_MISMATCH","V9_PREPARE_CPF_TRANSLATION")]
    [TestCase("RUNNER_V9_DEV_RAW_DECISIONS_INCOMPLETE","V9_PREPARE_TRANSLATED_COVERAGE")]
    [TestCase("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION","V9_THRESHOLD_RESOLUTION_GUARD")]
    public void Translation_guards_keep_their_known_code_without_private_exception_text(string guard,string point)
    {
        var row = ThresholdCutDiagnostics.Describe(4,14,100,"full-translation",
            new InvalidDataException(guard),false,point:point);
        Assert.That(row.Guard, Is.EqualTo(guard));
        Assert.That(row.Code, Is.EqualTo("GUARD_REJECTED"));
        Assert.That(row.ExceptionType, Is.EqualTo("InvalidDataException"));
        Assert.That(row.Category, Is.EqualTo("contract_guard"));
        Assert.That(row.Phase, Is.EqualTo("full-translation"));
        Assert.That(row.CodePoint, Is.Not.EqualTo("UNOBSERVED"));
    }

    [Test]
    public void Repeated_guard_preserves_the_observed_site_and_never_invents_a_translation_site()
    {
        var coverage=ThresholdCutDiagnostics.Describe(4,14,100,"full-translation",
            new InvalidDataException("RUNNER_V9_DEV_RAW_DECISIONS_INCOMPLETE"),false,
            point:"V9_PREPARE_FINAL_COVERAGE");
        Assert.That(coverage.CodePoint,Is.EqualTo("V9_PREPARE_FINAL_COVERAGE"));
        var sourceRead=ThresholdCutDiagnostics.Describe(4,14,100,"read-gold-open",
            new InvalidDataException("RUNNER_V9_CPF_REVIEW_ORIGIN_MISMATCH"),false);
        Assert.That(sourceRead.Guard,Is.EqualTo("RUNNER_V9_CPF_REVIEW_ORIGIN_MISMATCH"));
        Assert.That(sourceRead.CodePoint,Is.EqualTo("UNOBSERVED"));
        Assert.That(sourceRead.Phase,Is.EqualTo("read-gold-open"));
    }

    [Test]
    public void Wrapped_and_aggregate_guard_is_captured_without_exporting_wrapper_text()
    {
        var error = new AggregateException("private-wrapper", new IOException("private-other"),
            new InvalidOperationException("private-inner", new InvalidDataException("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION")));
        var row = ThresholdCutDiagnostics.Describe(4,14,100,"full-translation",error,false);
        Assert.That(row.Guard,Is.EqualTo("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION"));
        Assert.That(row.ExceptionType,Is.EqualTo("InvalidDataException"));
        Assert.That(JsonSerializer.Serialize(row),Does.Not.Contain("private"));
    }

    [Test]
    public void Terminal_bookkeeping_failure_cannot_overwrite_the_first_preparation_guard()
    {
        var path=Path.Combine(Path.GetTempPath(),Guid.NewGuid()+".jsonl");
        try
        {
            using(var journal=new ThresholdCutDiagnostics(path,4,14))
            {
                journal.Phase("full-translation");
                journal.Point("V9_THRESHOLD_RESOLUTION_GUARD");
                journal.Failed(new InvalidDataException("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION"));
                journal.Failed(new InvalidOperationException("private-terminal-failure"));
            }
            var row=JsonSerializer.Deserialize<ThresholdCutDiagnostics.Entry>(File.ReadLines(path).Last())!;
            Assert.That(row.Guard,Is.EqualTo("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION"));
            Assert.That(row.CodePoint,Is.EqualTo("V9_THRESHOLD_RESOLUTION_GUARD"));
            Assert.That(row.SecondaryExceptionType,Is.EqualTo("InvalidOperationException"));
            Assert.That(row.Transaction,Is.EqualTo("INDETERMINADO"));
            Assert.That(File.ReadAllText(path),Does.Not.Contain("private-terminal-failure"));
        }
        finally {File.Delete(path);}
    }

    [Test]
    public void Callback_failures_keep_a_closed_codepoint_and_honest_unknown_category()
    {
        var row=ThresholdCutDiagnostics.Describe(4,14,100,"full-translation",
            new ArgumentException("private-callback"),false,point:"V9_THRESHOLD_GRANTED_OBSERVER");
        Assert.That(row.CodePoint,Is.EqualTo("V9_THRESHOLD_GRANTED_OBSERVER"));
        Assert.That(row.Subphase,Is.EqualTo("granted-observer"));
        Assert.That(row.ExceptionType,Is.EqualTo("ArgumentException"));
        Assert.That(row.Code,Is.EqualTo("UNCLASSIFIED"));
        Assert.That(row.Guard,Is.Null);
    }

    [Test]
    public void Producer_schema_is_roundtrippable_and_can_export_a_synthetic_cross_language_control()
    {
        var rows=new[] {
            ThresholdCutDiagnostics.Describe(4,14,0,"full-translation",null,false),
            ThresholdCutDiagnostics.Describe(4,14,100,"full-translation",
                new InvalidDataException("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION"),false,
                point:"V9_THRESHOLD_RESOLUTION_GUARD"),
            ThresholdCutDiagnostics.Describe(4,14,101,"full-translation",
                new InvalidDataException("RUNNER_V9_THRESHOLD_INCOMPATIBLE_RESOLUTION"),false,
                point:"V9_THRESHOLD_RESOLUTION_GUARD",secondary:new InvalidOperationException("private-secondary")) };
        var lines=rows.Select(row=>JsonSerializer.Serialize(row)).ToArray();
        Assert.That(string.Join("\n",lines),Does.Not.Contain("private-secondary"));
        Assert.That(JsonSerializer.Deserialize<ThresholdCutDiagnostics.Entry>(lines[^1]),Is.EqualTo(rows[^1]));
        if(Environment.GetEnvironmentVariable("JORNADA_B14_DIAGNOSTIC_EXPORT") is { Length: >0 } path)
            File.WriteAllLines(path,lines);
    }

    [Test]
    public void Arbitrary_exception_messages_paths_and_data_never_enter_the_receipt()
    {
        const string secret = "SYNTHETIC_PRIVATE_MARKER_NOT_A_CREDENTIAL";
        var error = new InvalidOperationException(secret);
        error.Data["connection"] = secret;
        error.Data["V9PublicationTransactionCondition"] = secret;
        var row = ThresholdCutDiagnostics.Describe(4,14,100,secret,error,false,point:secret);
        var json = JsonSerializer.Serialize(row);
        Assert.That(json, Does.Not.Contain(secret));
        Assert.That(row.Operation,Is.EqualTo("unobserved"));
        Assert.That(row.Transaction,Is.EqualTo("INDETERMINADO"));
        Assert.That(row.SqlNumber,Is.Null);
    }

    [TestCase(false,"INDETERMINADO","INDETERMINADO")]
    [TestCase(true,"COMMIT_CONFIRMADO","CONFIRMADA")]
    public void Cancellation_after_commit_never_becomes_evidence_of_rollback(bool committed,string transaction,string publication)
    {
        var row=ThresholdCutDiagnostics.Describe(4,14,100,"publish-commit",new OperationCanceledException("private"),committed);
        Assert.That(row.Category,Is.EqualTo("cancelled"));
        Assert.That(row.Transaction,Is.EqualTo(transaction));
        Assert.That(row.Publication,Is.EqualTo(publication));
    }

    [Test]
    public void Proven_canonical_rollback_is_distinct_from_cleanup_or_an_unconfirmed_failure()
    {
        var error=new TimeoutException("private");
        error.Data["V9PublicationTransactionCondition"]="SERIALIZABLE_ROLLBACK_COMPLETED";
        var row=ThresholdCutDiagnostics.Describe(4,14,100,"publish-progressive-ledger",error,false);
        Assert.That(row.Category,Is.EqualTo("timeout"));
        Assert.That(row.SqlNumber,Is.Null);
        Assert.That(row.Transaction,Is.EqualTo("ROLLBACK_CONFIRMADO"));
    }

    [Test]
    public void Progressive_complete_lines_survive_failure_before_the_final_receipt()
    {
        var path=Path.Combine(Path.GetTempPath(),Guid.NewGuid()+".jsonl");
        try
        {
            using(var journal=new ThresholdCutDiagnostics(path,4,2))
            {
                journal.Phase("read-gold-open");
                using(var stream = new FileStream(path,FileMode.Open,FileAccess.Read,FileShare.ReadWrite))
                using(var reader = new StreamReader(stream))
                    Assert.That(reader.ReadToEnd().Split('\n',StringSplitOptions.RemoveEmptyEntries),Has.Length.EqualTo(2));
                journal.PublicationReturned();
                journal.Failed(new InvalidDataException("ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT"));
            }
            var last=JsonSerializer.Deserialize<ThresholdCutDiagnostics.Entry>(File.ReadLines(path).Last())!;
            Assert.That(last.Guard,Is.EqualTo("ENGINEERING_AFTER_COMMIT_BEFORE_RECEIPT"));
            Assert.That(last.Transaction,Is.EqualTo("COMMIT_CONFIRMADO"));
        }
        finally {File.Delete(path);}
    }

    [Test]
    public void Unavailable_journal_does_not_replace_the_failure_or_prevent_cleanup()
    {
        using var journal=new ThresholdCutDiagnostics(Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString(),"missing"),4,2);
        Assert.DoesNotThrow((Action)(()=>journal.Failed(new IOException("private"))));
        Assert.That(journal.Unavailable,Is.True);
    }
}
