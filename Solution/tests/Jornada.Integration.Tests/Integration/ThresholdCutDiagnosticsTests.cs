using System.Text.Json;
using NUnit.Framework;

namespace Jornada.Tests.Integration;

[TestFixture]
[Category("Integration")]
public sealed class ThresholdCutDiagnosticsTests
{
    [Test]
    public void Arbitrary_exception_messages_paths_and_data_never_enter_the_receipt()
    {
        const string secret = "SYNTHETIC_PRIVATE_MARKER_NOT_A_CREDENTIAL";
        var error = new InvalidOperationException(secret);
        error.Data["connection"] = secret;
        error.Data["V9PublicationTransactionCondition"] = secret;
        var row = ThresholdCutDiagnostics.Describe(4,14,100,secret,error,false);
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
