using System.Text.Json;
using System.Text.RegularExpressions;

namespace Jornada.Linkage.Runner;

public static partial class V9DevE2EFullCommand
{
    public const string HttpCohortFlag = "--v9-dev-integral-http-10k";

    internal static async Task VerifyHttpCohortAdmissionAsync()
    {
        using var stream = typeof(V9DevE2EFullCommand).Assembly.GetManifestResourceStream("E2eHttp10kAdmission.json")
            ?? throw new InvalidOperationException("HTTP_COHORT_ADMISSION_CONTRACT");
        using var contract = await JsonDocument.ParseAsync(stream);
        string Env(string key) => Environment.GetEnvironmentVariable(key) ?? "";
        var sha = Env("GITHUB_SHA");
        if (contract.RootElement.EnumerateObject().Any(p => Env(p.Name) != p.Value.GetString())
            || !Regex.IsMatch(sha, @"\A[0-9a-f]{40}\z") || sha != Env("JORNADA_E2E_EXACT_SHA")
            || sha != Env("GITHUB_WORKFLOW_SHA"))
            throw new InvalidOperationException("HTTP_COHORT_DISPATCH_SCOPE");

        var root = Env("JORNADA_V9_E2E_PRIVATE_ROOT");
        using var receipt = JsonDocument.Parse(await ReadPrivateAsync(root, "cohort-input.json"));
        var input = receipt.RootElement;
        if (input.GetProperty("inputFingerprint").GetString() != "5ef4212d3618373775ddb54263a0685b3f46a579ed3ed7e85ba46c07857fdcb8"
            || input.GetProperty("originalVersionsDigest").GetString() != "8b2b5ec25634c068fe2a7c9ee8f86869c72f160e53ea2592d7838119df74bf14"
            || input.GetProperty("baseIdentities").GetInt32() != 10000 || input.GetProperty("versions").GetInt32() != 23204)
            throw new InvalidDataException("HTTP_COHORT_DISPATCH_CORPUS");
    }
}
