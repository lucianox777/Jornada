using System.Text.Json;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Integration;

// Private custody evidence only; never used to choose or publish an identity.
internal sealed class IncrementalD7Witness
{
    private Guid observed;
    private long[]? expected;
    private readonly Dictionary<long,V9Stock2097EvidenceDiagnostic.Receipt> rows = new();
    internal void Observe(Guid run,long id,V9Stock2097EvidenceDiagnostic.Receipt receipt)
    {
        if(run==Guid.Empty || id<=0 || receipt is null || observed!=Guid.Empty && observed!=run
            || !rows.TryAdd(id,receipt)) throw new InvalidDataException("STOCK2097_D7_DUPLICATE_SOURCE");
        observed=run;
    }
    internal void Verify(Guid run,IReadOnlyList<long> ids)
    {
        if(run==Guid.Empty || ids.Any(id=>id<=0) || ids.Distinct().Count()!=ids.Count
            || !rows.Keys.ToHashSet().SetEquals(ids) || ids.Count>0 && observed!=run)
            throw new InvalidDataException("STOCK2097_D7_RECEIPT_COVERAGE");
        expected=ids.ToArray();
    }
    internal void Write(DirectoryInfo root,Guid run,Guid delivery,int cut,int evaluated)
    {
        if(expected is null || evaluated!=expected.Length) throw new InvalidDataException("STOCK2097_D7_RECEIPT_COVERAGE");
        Verify(run,expected);
        using var output=new FileStream(Path.Combine(root.FullName,$"stock-d7-{cut}.json"),FileMode.CreateNew);
        JsonSerializer.Serialize(output,new {run,delivery,cut,evaluated,coverageVerified=true,
            observations=rows.OrderBy(r=>r.Key).Select(r=>new {id=r.Key,receipt=r.Value})});
    }
}
