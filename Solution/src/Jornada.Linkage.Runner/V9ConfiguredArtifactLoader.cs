using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Linkage.Core;

namespace Jornada.Linkage.Runner;

/// <summary>
/// File-only V9 selection contract. This loader never reads or stages model parameters in SQL.
/// Production activation remains gated on complete V9 cohort/batch parity.
/// </summary>
public static class V9ConfiguredArtifactLoader
{
    private static readonly JsonSerializerOptions SelectionJsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow
    };

    public sealed record Selection(string ArtifactPath, string WinnerSha256, string? CalibratorThresholdsPath = null);

    // The approved version binds the parameters, both source receipts and the winner.
    internal const string ThresholdReportSha256 = "091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0";

    internal static V9CalibratorThresholds VerifyThresholdReport(byte[] bytes, string winner, decimal upper)
    {
        if (Convert.ToHexStringLower(SHA256.HashData(bytes)) != ThresholdReportSha256)
            throw new InvalidDataException("RUNNER_V9_THRESHOLD_DIGEST_MISMATCH");
        using var document = JsonDocument.Parse(bytes);
        var report = document.RootElement;
        var p = report.GetProperty("parameters");
        var parameters = new V9CalibratorThresholds(p.GetProperty("upper").GetDecimal(), p.GetProperty("lower").GetDecimal(),
            p.GetProperty("fdrTolerance").GetDecimal(), p.GetProperty("forTolerance").GetDecimal());
        parameters.Validate();
        if (report.GetProperty("schema").GetString() != "V9_CALIBRATOR_THRESHOLDS_V1" ||
            report.GetProperty("winnerSha256").GetString() != winner || parameters.Upper != upper ||
            report.GetProperty("embeddedUpper").GetDecimal() != upper)
            throw new InvalidDataException("RUNNER_V9_THRESHOLD_WINNER_MISMATCH");
        return parameters;
    }

    public sealed record Loaded(string ArtifactPath, string WinnerSha256, V9FittedSnapshot Snapshot);

    /// <summary>Nonpublishing in-memory V9 cohort runtime; no SQL model persistence.</summary>
    public static async Task<V9OperationalPinnedCohortRuntime> LoadCohortRuntimeAsync(
        string selectionFile, CancellationToken ct = default)
    {
        var loaded = await LoadAsync(selectionFile, ct);
        return V9OperationalPinnedCohortRuntime.FromVerifiedFileSnapshot(loaded.Snapshot);
    }

    public static async Task<Loaded> LoadAsync(string selectionFile, CancellationToken ct = default)
    {
        if (string.IsNullOrWhiteSpace(selectionFile))
            throw new InvalidDataException("RUNNER_V9_SELECTION_MISSING");
        var selectionPath = Path.GetFullPath(selectionFile);
        if (!File.Exists(selectionPath) || new FileInfo(selectionPath).LinkTarget is not null)
            throw new InvalidDataException("RUNNER_V9_SELECTION_INVALID");
        // Bound allocation before reading operator-controlled selection bytes.
        // The post-read check also detects growth during the read.
        if (new FileInfo(selectionPath).Length is 0 or > 65536)
            throw new InvalidDataException("RUNNER_V9_SELECTION_SIZE_INVALID");
        var bytes = await File.ReadAllBytesAsync(selectionPath, ct);
        if (bytes.Length is 0 or > 65536)
            throw new InvalidDataException("RUNNER_V9_SELECTION_SIZE_INVALID");
        var selection = JsonSerializer.Deserialize<Selection>(bytes, SelectionJsonOptions)
            ?? throw new InvalidDataException("RUNNER_V9_SELECTION_INVALID");
        if (string.IsNullOrWhiteSpace(selection.ArtifactPath) || string.IsNullOrWhiteSpace(selection.WinnerSha256))
            throw new InvalidDataException("RUNNER_V9_SELECTION_INVALID");
        // Reject malformed digests before resolving artifact names or accessing the filesystem.
        // The immutable package contract uses exactly 64 lowercase hexadecimal SHA-256 digits.
        if (selection.WinnerSha256.Length != 64
            || selection.WinnerSha256.Any(ch => !((ch >= '0' && ch <= '9') || (ch >= 'a' && ch <= 'f'))))
            throw new InvalidDataException("RUNNER_V9_ARTIFACT_SHA_INVALID");
        var artifact = Path.GetFullPath(selection.ArtifactPath, Path.GetDirectoryName(selectionPath)!);
        // Reject a link at the selected artifact path before opening it.
        // The pinned reader verifies bytes/SHA, but the selected path itself
        // must not be a mutable symlink controlled outside the package.
        if (!File.Exists(artifact) || new FileInfo(artifact).LinkTarget is not null)
            throw new InvalidDataException("RUNNER_V9_ARTIFACT_INVALID");
        var expectedName = V9ValidatedOperationalModelFile.FileName(selection.WinnerSha256);
        if (!string.Equals(Path.GetFileName(artifact), expectedName, StringComparison.Ordinal))
            throw new InvalidDataException("RUNNER_V9_ARTIFACT_SHA_MISMATCH");
        var snapshot = await V9ValidatedOperationalModelFile.ReadPinnedAsync(artifact, ct);
        if (!string.Equals(snapshot.ContentSha256, selection.WinnerSha256, StringComparison.Ordinal))
            throw new InvalidDataException("RUNNER_V9_ARTIFACT_SHA_MISMATCH");
        if (selection.CalibratorThresholdsPath is not null)
        {
            var report = new FileInfo(Path.GetFullPath(selection.CalibratorThresholdsPath, Path.GetDirectoryName(selectionPath)!));
            if (!report.Exists || report.LinkTarget is not null || report.Length is 0 or > 65536)
                throw new InvalidDataException("RUNNER_V9_THRESHOLD_REPORT_INVALID");
            VerifyThresholdReport(await File.ReadAllBytesAsync(report.FullName, ct), snapshot.ContentSha256, snapshot.Payload.Threshold);
            // Only a Runner-specific Master grant can authorize consumption for publication.
            throw new InvalidOperationException("RUNNER_V9_THRESHOLD_MASTER_GRANT_REQUIRED");
        }
        return new Loaded(artifact, selection.WinnerSha256, snapshot);
    }
}
