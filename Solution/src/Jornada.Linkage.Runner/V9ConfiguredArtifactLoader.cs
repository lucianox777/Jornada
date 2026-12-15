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

    public sealed record Selection(string ArtifactPath, string WinnerSha256, string? CalibratorThresholdsPath = null,
        Guid? RunnerThresholdGrant = null, bool Stock2097 = false, string? ParentArtifactPath = null);

    internal static V9CalibratorThresholds VerifyThresholdReport(byte[] bytes, string winner, decimal upper, byte[] approvedDigest)
    {
        if (!CryptographicOperations.FixedTimeEquals(SHA256.HashData(bytes), approvedDigest))
            throw new InvalidDataException("RUNNER_V9_THRESHOLD_DIGEST_MISMATCH");
        using var document = JsonDocument.Parse(bytes);
        var report = document.RootElement;
        var p = report.GetProperty("parameters");
        if (bytes.Length is 0 or > 65536 ||
            report.GetProperty("fdr").GetProperty("receiptSha256").GetString() != "66ac2f359b811b946f52b94adadff1b98507a03a929fa31a799c4eef0bf336c7" ||
            report.GetProperty("for").GetProperty("receiptSha256").GetString() != "25cf2d47810a238a5c2e84637aa771ef92a2972dabde5957d18430e3f11ef60e" ||
            report.GetProperty("fdr").GetProperty("check").GetProperty("status").GetString() != "APROVADO" ||
            report.GetProperty("for").GetProperty("check").GetProperty("status").GetString() != "APROVADO")
            throw new InvalidDataException("RUNNER_V9_THRESHOLD_RECEIPTS_INVALID");
        var parameters = new V9CalibratorThresholds(p.GetProperty("upper").GetDecimal(), p.GetProperty("lower").GetDecimal(),
            p.GetProperty("fdrTolerance").GetDecimal(), p.GetProperty("forTolerance").GetDecimal());
        parameters.Validate();
        if (report.GetProperty("schema").GetString() != "V9_CALIBRATOR_THRESHOLDS_V1" ||
            report.GetProperty("winnerSha256").GetString() != winner || parameters.Upper != upper ||
            report.GetProperty("embeddedUpper").GetDecimal() != upper)
            throw new InvalidDataException("RUNNER_V9_THRESHOLD_WINNER_MISMATCH");
        return parameters;
    }

    public sealed record Loaded(string ArtifactPath, string WinnerSha256, V9FittedSnapshot Snapshot)
    {
        internal RunnerThresholdGrant? Grant { get; init; }
    }

    /// <summary>Nonpublishing in-memory V9 cohort runtime; no SQL model persistence.</summary>
    public static async Task<V9OperationalPinnedCohortRuntime> LoadCohortRuntimeAsync(
        string selectionFile, CancellationToken ct = default)
    {
        var loaded = await LoadAsync(selectionFile, ct);
        return V9OperationalPinnedCohortRuntime.FromVerifiedFileSnapshot(loaded.Snapshot);
    }

    public static async Task<Loaded> LoadAsync(string selectionFile, CancellationToken ct = default) =>
        await LoadControlledAsync(selectionFile, null, Guid.Empty, ct);

    internal static async Task<Loaded> LoadControlledAsync(string selectionFile, Func<Guid,CancellationToken,Task<byte[]>>? authorization,
        Guid attempt, CancellationToken ct,
        Func<Guid,string,CancellationToken,Task<byte[]>>? stockAuthorization = null)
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
        if (selection.Stock2097)
        {
            if (stockAuthorization is null || attempt == Guid.Empty || selection.RunnerThresholdGrant is not Guid stockGrant
                || selection.ParentArtifactPath is null || selection.CalibratorThresholdsPath is null)
                throw new InvalidOperationException("STOCK2097_EXPLICIT_GRANT_REQUIRED");
            var parentPath = Path.GetFullPath(selection.ParentArtifactPath, Path.GetDirectoryName(selectionPath)!);
            var reportPath = Path.GetFullPath(selection.CalibratorThresholdsPath, Path.GetDirectoryName(selectionPath)!);
            if (!File.Exists(parentPath) || new FileInfo(parentPath).LinkTarget is not null
                || Path.GetFileName(parentPath) != V9ValidatedOperationalModelFile.FileName(V9DevRunnerSetup.Campaign38Winner)
                || !File.Exists(reportPath) || new FileInfo(reportPath).LinkTarget is not null
                || new FileInfo(reportPath).Length is 0 or > 65536)
                throw new InvalidDataException("STOCK2097_ARTIFACT_BINDING");
            var parent = await V9ValidatedOperationalModelFile.ReadPinnedAsync(parentPath, ct);
            V9Stock2097Configuration.VerifySnapshots(parent, snapshot);
            var approved = await stockAuthorization(stockGrant, snapshot.ContentSha256, ct);
            var report = await File.ReadAllBytesAsync(reportPath, ct);
            var parameters = V9Stock2097Configuration.Verify(report, approved, parent, snapshot);
            return new Loaded(artifact, snapshot.ContentSha256, snapshot)
            { Grant = new(stockGrant, attempt, Convert.ToHexStringLower(approved), Convert.ToBase64String(report), parameters)
                { Stock2097 = true, WinnerSha256 = snapshot.ContentSha256 } };
        }
        if (selection.ParentArtifactPath is not null
            || snapshot.Payload.UnpublishedTermPolicy == Jornada.Contracts.V9TfUnpublishedTermPolicyV9.ImputeContextPopulation)
            throw new InvalidOperationException("STOCK2097_DISABLED");
        if (selection.CalibratorThresholdsPath is not null)
        {
            var report = new FileInfo(Path.GetFullPath(selection.CalibratorThresholdsPath, Path.GetDirectoryName(selectionPath)!));
            if (!report.Exists || report.LinkTarget is not null || report.Length is 0 or > 65536)
                throw new InvalidDataException("RUNNER_V9_THRESHOLD_REPORT_INVALID");
            if (authorization is null || selection.RunnerThresholdGrant is not Guid id || snapshot.ContentSha256 != V9DevRunnerSetup.Campaign38Winner)
                throw new InvalidOperationException("RUNNER_V9_THRESHOLD_MASTER_GRANT_REQUIRED");
            var approved = await authorization(id,ct);
            var bytesReport = await File.ReadAllBytesAsync(report.FullName, ct);
            var parameters = VerifyThresholdReport(bytesReport, snapshot.ContentSha256,
                snapshot.Payload.Threshold, approved);
            return new Loaded(artifact, selection.WinnerSha256, snapshot)
                { Grant = new(id, attempt, Convert.ToHexStringLower(approved), Convert.ToBase64String(bytesReport), parameters) };
        }
        if (selection.RunnerThresholdGrant.HasValue) throw new InvalidDataException("RUNNER_V9_THRESHOLD_REPORT_INVALID");
        return new Loaded(artifact, selection.WinnerSha256, snapshot);
    }
}
