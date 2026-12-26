using System.Text.Json;

namespace Jornada.Linkage.Parameters.Worker;

internal static class V9StandardPopulation
{
    // A cohort cannot authorize its own profile. Legacy callers omit the dispatch input.
    internal static bool Matches(JsonElement manifest)
    {
        var actual = manifest.GetProperty("population_profile").GetString();
        switch (Environment.GetEnvironmentVariable("JORNADA_V9_POPULATION_PROFILE"))
        {
            case null:
            case "demographic-primary":
                return actual == "DEMOGRAPHIC_PRIMARY_V1";
            case "SP_DECADE_TWINS_V1":
                return actual == "SP_DECADE_TWINS_V1"
                    && manifest.GetProperty("base_inputs").GetProperty("mode").GetString() == "DEMOGRAPHIC_PRIMARY_V1"
                    && manifest.GetProperty("period_sha256").GetString()
                        == "a0778b91ca36c03b0dbb8a6fe366169b94cd5631aea1dee70bad12f3f2c96878"
                    && manifest.GetProperty("sinasc_sp_sha256").GetString()
                        == "669675dd59d054911bb88ac78ff4a2ee6ac35b4500c3194006b36ce2512a8551"
                    && manifest.GetProperty("twin_deliveries").TryGetInt32(out var twins)
                    && twins >= 0 && twins <= manifest.GetProperty("synthetic_population").GetInt32() / 2;
            default:
                return false;
        }
    }
}
