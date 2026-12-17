using System.Runtime.CompilerServices;
using Jornada.Contracts;
using Jornada.Linkage.Core;
using Jornada.Linkage.Runner;

using Jornada.Tests.Integration;

namespace Jornada.InstrumentalTests;

[TestFixture,Category("Integration")]
public sealed class IncrementalD7WitnessTests
{
    private static V9Stock2097EvidenceDiagnostic.Receipt Empty() => new(0,0,0,0,0,0,0,0,false,
        new Dictionary<string,long>(),new Dictionary<string,long>());
    [Test]
    public void Complete_receipts_are_written_once_with_independent_membership()
    {
        var run=Guid.NewGuid();var delivery=Guid.NewGuid();var witness=new IncrementalD7Witness();
        witness.Observe(run,11,Empty());witness.Observe(run,12,Empty());
        witness.Verify(run,[12,11]);
        var path=Path.Combine(Path.GetTempPath(),Guid.NewGuid().ToString("N"));Directory.CreateDirectory(path);
        try {
            witness.Write(new DirectoryInfo(path),run,delivery,1,2);
            using var doc=System.Text.Json.JsonDocument.Parse(File.ReadAllText(Path.Combine(path,"stock-d7-1.json")));
            Assert.That(doc.RootElement.GetProperty("observations").GetArrayLength(),Is.EqualTo(2));
            Assert.Throws<IOException>((Action)(()=>witness.Write(new DirectoryInfo(path),run,delivery,1,2)));
        } finally {Directory.Delete(path,true);}
    }
    [Test]
    public void Duplicate_missing_unexpected_and_cross_run_receipts_are_refused()
    {
        var run=Guid.NewGuid();var witness=new IncrementalD7Witness();witness.Observe(run,11,Empty());
        Assert.Throws<InvalidDataException>((Action)(()=>witness.Observe(run,11,Empty())));
        Assert.Throws<InvalidDataException>((Action)(()=>witness.Observe(Guid.NewGuid(),12,Empty())));
        foreach(var ids in new long[][]{[],[11,12],[12],[11,11]})
            Assert.Throws<InvalidDataException>((Action)(()=>witness.Verify(run,ids)));
        Assert.Throws<InvalidDataException>((Action)(()=>witness.Write(new DirectoryInfo(Path.GetTempPath()),run,Guid.NewGuid(),1,0)));
    }
    [Test]
    public void Real_scorer_still_refuses_stock_grant_without_D7_observer()
    {
        // Stop at the real precondition, before any SQL, model or publication.
        var scorer=(V9ControlledDevCohortScorer)RuntimeHelpers.GetUninitializedObject(typeof(V9ControlledDevCohortScorer));
        var grant=new RunnerThresholdGrant(Guid.NewGuid(),Guid.NewGuid(),new string('a',64),"",
            new V9CalibratorThresholds(.95m,.05m,.01m,.05m)){Stock2097=true};
        typeof(V9ControlledDevCohortScorer).GetProperty("Grant",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)!.SetValue(scorer,grant);
        var error=Assert.ThrowsAsync<InvalidOperationException>((Func<Task>)(async()=>await scorer.PrepareAsync(Guid.NewGuid(),
            new(Guid.NewGuid(),9,"TEST_ONLY",.95m,.5m),[],default)));
        Assert.That(error!.Message,Is.EqualTo("STOCK2097_D7_DIAGNOSTIC_REQUIRED"));
    }
}
