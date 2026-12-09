#if INCREMENTAL_RANK_PROBE
using System.Globalization;
using System.Security.Cryptography;
using System.Text.Json;

namespace Jornada.Tests.Integration;

// Host-side evaluator. Its input and truth never enter the offline app container.
internal static class Lower38FrameEvaluation
{
    internal static async Task RunAsync(string[] args)
    {
        var root = Environment.GetEnvironmentVariable("JORNADA_V9_E2E_PRIVATE_ROOT");
        var temp = Environment.GetEnvironmentVariable("RUNNER_TEMP");
        var order = Environment.GetEnvironmentVariable("JORNADA_P3_TARGET_ORDER");
        bool training = args is ["lower38-evaluate", "TRAIN"] && order == "lower38-train";
        bool validation = args is ["lower38-evaluate", "VALIDATION", _] && order == "lower38-validation";
        if ((!training && !validation) || OperatingSystem.IsWindows() || root is null || temp is null ||
            Environment.GetEnvironmentVariable("GITHUB_ACTIONS") != "true" ||
            Environment.GetEnvironmentVariable("GITHUB_REPOSITORY") != "lucianox777/Jornada" ||
            Environment.GetEnvironmentVariable("GITHUB_REF_PROTECTED") != "true" ||
            Environment.GetEnvironmentVariable("GITHUB_REF") != "refs/heads/master" ||
            Environment.GetEnvironmentVariable("GITHUB_EVENT_NAME") != "workflow_dispatch" ||
            Environment.GetEnvironmentVariable("RUNNER_ENVIRONMENT") != "github-hosted")
            throw new InvalidDataException("LOWER38_EVALUATOR_SCOPE");
        var folder = new DirectoryInfo(root);
        if (!folder.Exists || folder.LinkTarget != null || folder.Parent?.FullName != temp ||
            !folder.Name.StartsWith("winner38.", StringComparison.Ordinal) ||
            (File.GetUnixFileMode(root) & (UnixFileMode)63) != 0)
            throw new InvalidDataException("LOWER38_EVALUATOR_CUSTODY");
        var evaluator = new DirectoryInfo(Path.Combine(root, "panel-evaluator"));
        var file = new FileInfo(Path.Combine(evaluator.FullName, "frame.json"));
        if (!evaluator.Exists || evaluator.LinkTarget != null || !file.Exists || file.LinkTarget != null ||
            file.Length is <= 0 or > 64 * 1024 * 1024)
            throw new InvalidDataException("LOWER38_EVALUATOR_FRAME");
        var evidence = await File.ReadAllBytesAsync(file.FullName);
        // A separate admission gate verifies the reference stock and equivalence
        // before invoking this method. Bind the measured frame size independently.
        using var document = JsonDocument.Parse(evidence);
        var frame = document.RootElement;
        if (frame.GetProperty("bases").GetArrayLength() != 12_000 ||
            frame.GetProperty("admissions").EnumerateArray().GroupBy(a => a.GetProperty("base").GetString())
                .Any(g => g.Count() > 4))
            throw new InvalidDataException("LOWER38_EVALUATOR_PANEL");
        object? result;
        if (training)
        {
            result = Lower38TrainFrame.HasTrainingSupport(evidence) ? Lower38TrainFrame.Evaluate(evidence, 4, true) : null;
        }
        else
        {
            if (!decimal.TryParse(args[2], NumberStyles.AllowDecimalPoint, CultureInfo.InvariantCulture, out var floor))
                throw new InvalidDataException("LOWER38_VALIDATION_FLOOR");
            result = Lower38TrainFrame.ValidateFrozen(evidence, floor, 4);
        }
        await using var output = new FileStream(Path.Combine(evaluator.FullName, "evaluation.json"), FileMode.CreateNew);
        await JsonSerializer.SerializeAsync(output, new { partition = args[1], bases = 12_000, cap = 4,
            configurations = 94, alpha = .05, frameSha256 = Convert.ToHexStringLower(SHA256.HashData(evidence)),
            iidValidated = false, operationallyCertified = false, result }, JsonSerializerOptions.Web);
    }
}
#endif
