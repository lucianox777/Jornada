using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Linkage.Core;

namespace Jornada.Linkage.Runner;

/// <summary>Experimental binding, not a certification of the policy-derived model.</summary>
internal static class V9Stock2097Configuration
{
    internal const string EnabledSetting = "Linkage:V9Stock2097:Enabled";
    internal const string ParameterReceiptSha256 = "091f48097072fd396a9c66f1acce08a5554cfb3e53ab2fb8e9d9706ee7358cb0";

    internal static byte[] Create(V9FittedSnapshot parent, V9FittedSnapshot child, byte[] parameters)
    {
        VerifySnapshots(parent, child);
        var p = V9ConfiguredArtifactLoader.VerifyThresholdReport(parameters, parent.ContentSha256,
            parent.Payload.Threshold, Convert.FromHexString(ParameterReceiptSha256));
        if (p.Lower != .05m) throw new InvalidDataException("STOCK2097_LOWER_MISMATCH");
        return JsonSerializer.SerializeToUtf8Bytes(new
        {
            schema = V9Stock2097Snapshot.Policy,
            parentSha256 = parent.ContentSha256, winnerSha256 = child.ContentSha256,
            parameters = new { upper = p.Upper, lower = p.Lower, fdrTolerance = p.FdrTolerance, forTolerance = p.ForTolerance },
            parameterReceiptBase64 = Convert.ToBase64String(parameters),
            scientificVerification = "NAO_AVALIADO",
            policyOnlyDerivation = true
        });
    }

    internal static V9CalibratorThresholds Verify(byte[] bytes, byte[] approved,
        V9FittedSnapshot parent, V9FittedSnapshot child)
    {
        VerifySnapshots(parent, child);
        if (bytes.Length is 0 or > 65536 || !CryptographicOperations.FixedTimeEquals(SHA256.HashData(bytes), approved))
            throw new InvalidDataException("STOCK2097_CONFIGURATION_DIGEST_MISMATCH");
        using var document = JsonDocument.Parse(bytes);
        var root = document.RootElement;
        if (root.GetProperty("schema").GetString() != V9Stock2097Snapshot.Policy
            || root.GetProperty("parentSha256").GetString() != parent.ContentSha256
            || root.GetProperty("winnerSha256").GetString() != child.ContentSha256
            || root.GetProperty("scientificVerification").GetString() != "NAO_AVALIADO"
            || !root.GetProperty("policyOnlyDerivation").GetBoolean())
            throw new InvalidDataException("STOCK2097_CONFIGURATION_BINDING");
        var receipt = Convert.FromBase64String(root.GetProperty("parameterReceiptBase64").GetString()!);
        var p = V9ConfiguredArtifactLoader.VerifyThresholdReport(receipt, parent.ContentSha256,
            child.Payload.Threshold, Convert.FromHexString(ParameterReceiptSha256));
        var actual = root.GetProperty("parameters");
        if (p.Lower != .05m || actual.GetProperty("upper").GetDecimal() != p.Upper
            || actual.GetProperty("lower").GetDecimal() != p.Lower
            || actual.GetProperty("fdrTolerance").GetDecimal() != p.FdrTolerance
            || actual.GetProperty("forTolerance").GetDecimal() != p.ForTolerance)
            throw new InvalidDataException("STOCK2097_PARAMETERS_MISMATCH");
        return p;
    }

    internal static void VerifySnapshots(V9FittedSnapshot parent, V9FittedSnapshot child)
    {
        if (parent.ContentSha256 != V9DevRunnerSetup.Campaign38Winner)
            throw new InvalidDataException("STOCK2097_PARENT_NOT_38");
        V9Stock2097Snapshot.Verify(parent, child);
    }
}
