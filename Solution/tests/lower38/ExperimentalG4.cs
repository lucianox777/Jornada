// Only included by Anatomy1931.targets in disposable diagnostic builds.
using Jornada.Contracts;

namespace Jornada.Linkage.Runner;

public static class ExperimentalG4
{
    public static bool Excludes(string? name, DateOnly? birth, string? mother,
        string? other, DateOnly? date, string? maternal) =>
        birth.HasValue && birth == date &&
        CompositeNominalComparisonV9.Classify(mother, maternal) == CompositeNominalLevelV9.ExactFull &&
        CompositeNominalComparisonV9.Classify(name, other) is CompositeNominalLevelV9.ExactLast or CompositeNominalLevelV9.Other;
}
