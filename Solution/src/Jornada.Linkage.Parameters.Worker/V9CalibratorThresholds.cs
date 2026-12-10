using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Contracts;

namespace Jornada.Linkage.Parameters.Worker;

public sealed record V9CalibratorThresholds(decimal Upper = .95m, decimal Lower = .05m,
    decimal FdrTolerance = .01m, decimal ForTolerance = .05m)
{
    public void Validate()
    {
        if (Lower < 0 || Upper > 1 || Lower >= Upper || FdrTolerance is < 0 or > 1 || ForTolerance is < 0 or > 1)
            throw new ArgumentOutOfRangeException(nameof(V9CalibratorThresholds));
    }

    // Eligibility only. The caller must supply the evidence and blocking guards for this observation.
    public string Region(ProbabilisticLinkageDecision decision, bool evidenceComplete, bool identifiedBlockingLoss)
    {
        Validate();
        if (decision.MelhorCandidatoUuid is null) return "SEM_CANDIDATO";
        if (decision.Status == ResolutionStatus.CONFLITO || identifiedBlockingLoss || !evidenceComplete)
            return "INDEFINIDA";
        if (decision.MelhorScore is < 0 or > 1) throw new InvalidDataException("Posterior inválido.");
        if (!(decision.Status == ResolutionStatus.RESOLVIDO && decision.Motivo is null ||
              decision.Status == ResolutionStatus.NAO_RESOLVIDO && decision.Motivo == "ABAIXO_T_LINKAGE"))
            return "INDEFINIDA";
        if (decision.MelhorScore < Lower) return "ELEGIVEL_NOVA_IDENTIDADE";
        return decision.MelhorScore >= Upper ? "ELEGIVEL_VINCULO" : "INDEFINIDA";
    }
}

public static class V9CalibratorThresholdReport
{
    private static readonly JsonSerializerOptions Format = new() { WriteIndented = true, PropertyNamingPolicy = JsonNamingPolicy.CamelCase };
    public static string Serialize(object report) => JsonSerializer.Serialize(report, Format);

    public const string Winner = "6655a82cdda7f46f95896ce0a9abe26cc17ff290665a8347adb1a13683ec68ee";
    private const string Validation = "66ac2f359b811b946f52b94adadff1b98507a03a929fa31a799c4eef0bf336c7";
    private const string Train = "25cf2d47810a238a5c2e84637aa771ef92a2972dabde5957d18430e3f11ef60e";

    private static JsonDocument Receipt(string path, string digest)
    {
        var bytes = File.ReadAllBytes(path);
        if (Convert.ToHexStringLower(SHA256.HashData(bytes)) != digest)
            throw new InvalidDataException("Digest de recibo divergente.");
        return JsonDocument.Parse(bytes);
    }

    public sealed record Check(string Status, int? Correct = null, int? Errors = null,
        decimal? Observed = null, decimal? UpperBound = null);

    public static Check Verify(int correct, int errors, decimal? observed, decimal? bound, decimal tolerance)
    {
        if (correct < 0 || errors < 0 || observed is < 0 or > 1 || bound is < 0 or > 1 ||
            bound < observed || tolerance is < 0 or > 1) return new("ERRO");
        if ((long)correct + errors == 0 || observed == null || bound == null)
            return new("INCONCLUSIVO", correct, errors, observed, bound);
        return new(bound <= tolerance ? "APROVADO" : "REPROVADO", correct, errors, observed, bound);
    }

    private static Check FromReceipt(Func<Check> read)
    {
        try { return read(); }
        catch (Exception e) when (e is IOException or UnauthorizedAccessException or InvalidDataException
            or JsonException or InvalidOperationException or KeyNotFoundException or FormatException)
        {
            return new("ERRO");
        }
    }

    private static Check UpperCheck(V9CalibratorThresholds parameters, string validationPath, out decimal? embeddedUpper)
    {
        embeddedUpper = null;
        using var validation = Receipt(validationPath, Validation);
        var v = validation.RootElement;
        if (v.GetProperty("selectedValidationSnapshotSha256").GetString() != Winner)
            throw new InvalidDataException("Vencedor VALIDATION divergente.");
        // Reproduce the historical three-finalist selection under its original plan.
        // The new tolerances only verify the configured thresholds downstream.
        using var plan = Receipt(Path.Combine(Path.GetDirectoryName(Path.GetFullPath(validationPath))!, "plan.json"),
            "4cd84081f8aec0c648c0ee11a85e2286a6b3afded42c3750a2071e9cdf5ab310");
        var calibration = plan.RootElement.GetProperty("Calibration");
        var selected = V9NestedCalibrationCli.SelectScientificWinner(
            v.GetProperty("measured").Deserialize<V9FrozenHoldoutEvaluation[]>()!,
            calibration.GetProperty("SelectionPolicy").Deserialize<V9BootstrapPareto2D.SelectionPolicy>()!,
            calibration.GetProperty("Budget").GetProperty("MaximumBlockingFalseDegreeP99").GetDouble());
        if (selected?.SnapshotSha256 != Winner) throw new InvalidDataException("Seleção histórica divergente.");
        var metric = v.GetProperty("measured").EnumerateArray().Single(row =>
            row.GetProperty("SnapshotSha256").GetString() == Winner).GetProperty("Metric");
        embeddedUpper = metric.GetProperty("Threshold").GetDecimal();
        return parameters.Upper == embeddedUpper
            ? Verify(metric.GetProperty("TrueAcceptedSourceObservations").GetInt32(),
                metric.GetProperty("FalseAcceptedSourceObservations").GetInt32(),
                metric.GetProperty("FdrAfterResolve").GetDecimal(),
                metric.GetProperty("ConditionalClusterCpFdrUpper").GetDecimal(), parameters.FdrTolerance)
            : new Check("NÃO AVALIADO");
    }

    private static Check LowerCheck(V9CalibratorThresholds parameters, string trainPath)
    {
        using var train = Receipt(trainPath, Train);
        var t = train.RootElement;
        if (t.GetProperty("winner").GetString() != Winner || t.GetProperty("partition").GetString() != "TRAIN")
            throw new InvalidDataException("Procedência TRAIN incompatível.");
        var floor = t.GetProperty("evaluation").GetProperty("result").GetProperty("points").EnumerateArray()
            .SingleOrDefault(row => row.GetProperty("threshold").GetDecimal() == parameters.Lower);
        return floor.ValueKind == JsonValueKind.Undefined ? new Check("NÃO AVALIADO") :
            Verify(floor.GetProperty("tn").GetInt32(), floor.GetProperty("fn").GetInt32(),
                floor.GetProperty("for").GetDecimal(), floor.GetProperty("upperFor").GetDecimal(), parameters.ForTolerance);
    }

    public static object Read(V9CalibratorThresholds parameters, string validationPath, string trainPath)
    {
        parameters.Validate();
        decimal? embeddedUpper = null;
        var fdr = FromReceipt(() => UpperCheck(parameters, validationPath, out embeddedUpper));
        var verification = FromReceipt(() => LowerCheck(parameters, trainPath));
        return new { schema = "V9_CALIBRATOR_THRESHOLDS_V1", winnerSha256 = Winner, parameters,
            embeddedUpper, matchesWinnerUpper = parameters.Upper == embeddedUpper,
            fdr = new { partition = "VALIDATION", run = "44970012048/1", artifact = "14742472448",
                receiptSha256 = Validation, check = fdr, limitation = "Limite condicional da campanha #38." },
            @for = new { partition = "TRAIN", run = "48216123928/1", artifact = "16244517486",
                receiptSha256 = Train, check = verification, limitation = "Sem avaliação independente do piso." },
            independentlyValidatedTogether = false, operationallyCertified = false };
    }
}
