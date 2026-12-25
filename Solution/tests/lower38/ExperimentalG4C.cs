// Only the disposable #1931 build. Never use truth labels or rewrite the physical census.
using Jornada.Linkage.Parameters.Worker;

namespace Jornada.Linkage.Runner;

internal static class ExperimentalG4C
{
    internal const string Empty = "SEM_CANDIDATO_NO_RULESET_BLOCKING";

    internal static bool Emptied(V9ControlledDevSecureEvidenceScore.Receipt census, int remaining) =>
        census.CompleteForThreshold && census.ScoreableRecords > 0 && remaining == 0;

    internal static void CheckSilverFixture(IReadOnlyList<V9PhysicalCalibrationObservation> panel)
    {
        var hit = new V9DevDirectionalScore(1,2,0.8m,1m);
        if (!EmptySilver(panel,[hit]).SetEquals([1]) ||
            EmptySilver(panel,[hit with { Posterior=null, LogOdds=null }]).Count != 0 ||
            EmptySilver(panel,[hit,new(1,3,0.7m,1m)]).Count != 0 ||
            EmptySilver(panel,[]).Count != 0)
            throw new InvalidDataException("G4C_SILVER_FIXTURE");
    }

    // Only r1's presence bit changes. Preserve the full authenticated graph and
    // directional posteriors, including D1/D2's independent SQL witnesses.
    internal static HashSet<int> EmptySilver(IReadOnlyList<V9PhysicalCalibrationObservation> panel,
        IReadOnlyList<V9DevDirectionalScore> directions)
    {
        var empty = new HashSet<int>();
        foreach (var group in directions.GroupBy(d => d.Source))
        {
            var a = panel[group.Key-1];
            if (group.All(d => {
                var b = panel[d.Target-1];
                return d.Posterior.HasValue && ExperimentalG4.Excludes(a.PersonName, a.BirthDate,
                    a.MotherName, b.PersonName, b.BirthDate, b.MotherName);
            })) empty.Add(group.Key);
        }
        return empty;
    }
}
