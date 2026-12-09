using Jornada.Linkage.Parameters.Worker;
using Jornada.Tests.Integration;

namespace Jornada.Tests.ScientificControls;

[TestFixture, Category("Integration")]
public sealed class Lower38PanelSilverTests
{
    [Test]
    public void Sealed_query_keeps_full_components_original_ties_and_independent_ordinals()
    {
        int[] units = [0, 0, 0, 0, 0, 11, 22, 11, 33];
        var rows = units.Select((_, i) => new V9PhysicalCalibrationObservation(i + 1,
            "UNLABELED", "DEV", $"G{i}", "ANA COSTA", "MARIA SOUSA", new DateOnly(1983, 2, i == 8 ? 5 : 3))).ToArray();
        (int A, int B)[] sql = [(1, 2), (1, 6), (2, 7), (3, 4), (4, 6), (4, 8),
            (5, 7), (6, 7), (6, 8), (7, 9)];
        var panel = new Lower38PanelSilver(rows, units, sql);
        foreach (var unit in new[] {11, 22, 33, 11})
        {
            var graph = panel.Project(unit);
            var full = rows.Where(row => units[row.ObservationId - 1] == 0 || units[row.ObservationId - 1] == unit).ToArray();
            var positions = full.Select((row, i) => (row.ObservationId, Index: i + 1)).ToDictionary();
            var allEdges = sql.Where(e => positions.ContainsKey(e.A) && positions.ContainsKey(e.B))
                .Select(e => (A: positions[e.A], B: positions[e.B])).ToArray();
            var expectedRows = full.Select((row, i) => row with { ObservationId = i + 1 }).ToArray();
            var actualIds = graph.Rows.Select(row => row.ObservationId).ToHashSet();
            Assert.That(graph.Edges, Is.EqualTo(allEdges.Where(e => actualIds.Contains(e.A) || actualIds.Contains(e.B)).Order()));
            Assert.That(graph.QueryPositions, Is.EqualTo(Enumerable.Range(6, full.Length - 5)));
            var physical = Group(expectedRows, allEdges);
            var reduced = Group(graph.Rows, graph.Edges);
            foreach (var id in graph.QueryPositions)
            {
                var group = physical.IdentityByObservation[id];
                Assert.That(reduced.IdentityByObservation[id], Is.EqualTo(group));
                Assert.That(reduced.IdentityByObservation.Where(x => x.Value == group),
                    Is.EquivalentTo(physical.IdentityByObservation.Where(x => x.Value == group)));
            }
        }
        var batches = panel.IndependentBatches();
        Assert.That(batches.Select(b => string.Join(",", b)), Is.EqualTo(new[] {"11,33", "22"}));
        var fullBatch = panel.FullBatch(batches[0]);
        Assert.That(fullBatch.OriginalPositions, Is.EqualTo(new[] {1,2,3,4,5,6,8,9}));
        Assert.Throws<InvalidDataException>((Action)(() => panel.FullBatch([11, 22])));
        var onlyThroughContext = new Lower38PanelSilver(rows, units, [(1,2),(1,6),(2,7)]);
        Assert.Throws<InvalidDataException>((Action)(() => onlyThroughContext.FullBatch([11, 22])));
        Assert.That(panel.Project(33).Rows.Length, Is.EqualTo(1));
        Assert.That(panel.Project(11).Rows.Select(row => row.ObservationId), Is.EqualTo(new[] {1,2,3,4,5,6,7}));
        Assert.Throws<InvalidDataException>((Action)(() => _ = new Lower38PanelSilver(rows, units, sql.Append(sql[^1]).ToArray())));

        // Weak edges cross dates and still count for ranking. A longer chain
        // cannot propagate membership across the native birth-date guard.
        var dates = rows.Select((r, i) => r with {BirthDate = new DateOnly(1980, 1, i + 1)}).ToArray();
        dates[5] = dates[5] with {BirthDate = dates[0].BirthDate};
        dates[6] = dates[6] with {BirthDate = dates[3].BirthDate};
        int[] one = [0,0,0,0,0,11,22,33,44];
        (int A,int B)[] chain = [(1,2),(1,6),(2,3),(3,4),(4,5),(4,7)];
        var trimmed = new Lower38PanelSilver(dates, one, chain);
        Assert.That(trimmed.Project(11).OriginalPositions, Is.EqualTo(new[] {1,2,6}));
        Assert.That(trimmed.Project(22).OriginalPositions, Is.EqualTo(new[] {3,4,5,7}));
        Assert.That(trimmed.IndependentBatches(), Has.Length.EqualTo(1));
        foreach (var unit in new[] {11,22})
        {
            var slice = trimmed.Project(unit);
            var native = trimmed.FullBatch([unit]);
            var focal = slice.QueryPositions.Single();
            Assert.That(Group(slice.Rows, slice.Edges).IdentityByObservation[focal],
                Is.EqualTo(Group(native.Rows, native.Edges).IdentityByObservation[focal]));
        }
        dates[5] = dates[5] with { BirthDate = null };
        var noBirth = new Lower38PanelSilver(dates, one, chain).Project(11);
        Assert.That(noBirth.OriginalPositions, Is.EqualTo(new[] {1,2,6}));
        dates[0] = dates[0] with { BirthDate = null };
        var sharedNull = new Lower38PanelSilver(dates, one, [(1,6),(1,7)]);
        Assert.Throws<InvalidDataException>((Action)(() => sharedNull.FullBatch([11,22])));

        static V9BlindIncrementalGroupingResult Group(V9PhysicalCalibrationObservation[] source,
            (int A, int B)[] edges) => V9BlindIncrementalIdentityGrouping.BuildDev(source,
                edges.Select(e => new V9BlindFsSqlEdge(e.A, e.B, 9m, 9m)).ToArray(), .99m, 4);
    }
}
