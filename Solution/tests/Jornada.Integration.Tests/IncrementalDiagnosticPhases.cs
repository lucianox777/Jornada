using System.Diagnostics;
using Microsoft.Data.SqlClient;

namespace Jornada.Tests.Integration;

// Only constant labels and a monotonic elapsed time enter the private phase journal.
internal sealed class IncrementalDiagnosticPhases(string path)
{
    private readonly Stopwatch clock = Stopwatch.StartNew();
    private string current = "queue";
    private string operation = "full-admission";

    internal void Phase(string name)
    {
        current = name switch
        {
            "full-admission" or "full-lease" => "queue",
            "full-freeze-universe" or "full-read-frozen" or "full-prepare" or "full-persist-batches" => "linkage",
            "read-snapshot-authentication" or "read-gold-candidates" or "read-secure-origins"
                or "read-silver-graph" or "full-grouping" or "full-gold-scoring" or "full-translation" => "linkage",
            "read-gold-plan" or "read-gold-open" or "read-gold-stream" or "read-gold-independent"
                or "read-gold-hydrate" or "read-gold-membership-guard" or "read-gold-remount" => "linkage",
            "read-blocking-maintenance" => "index",
            "full-publication" or "publish-progressive-ledger" or "publish-recompose-gold"
                or "publish-serving" or "publish-commit" => "publication",
            "publish-lock" or "publish-counts" or "publish-integrity" or "publish-cpf-review"
                or "publish-threshold-proposal" or "publish-progressive" or "publish-conflicts"
                or "publish-transitions" or "publish-run-update" => "publication",
            "publish-blocking" or "publish-blocking-v9-maintenance" => "index",
            _ => throw new InvalidDataException("INCREMENTAL_PROBE_UNKNOWN_PHASE")
        };
        operation = name;
        Record("ok");
    }

    internal void Record(string error) =>
        File.AppendAllText(path, $"{current}|{clock.ElapsedMilliseconds}|{error}|{operation}\n");

    internal static string Classify(Exception exception)
    {
        for (Exception? e = exception; e != null; e = e.InnerException)
        {
            if (e is OutOfMemoryException) return "memory";
            if (e is IOException && (e.HResult & 0xffff) is 28 or 39 or 112) return "disk";
            if (e is SqlException sql)
                foreach (SqlError err in sql.Errors)
                    switch (err.Number)
                    {
                        case -2: case 1222: case 8645: return "sql_timeout";
                        case 1205: return "deadlock";
                        case 701: return "memory";
                        case 1101: case 1105: case 9002: return "disk";
                    }
            if (e is InvalidDataException && e.Message.StartsWith("INCREMENTAL_PROBE_", StringComparison.Ordinal))
                return "instrument_assertion";
        }
        return "other";
    }
}
