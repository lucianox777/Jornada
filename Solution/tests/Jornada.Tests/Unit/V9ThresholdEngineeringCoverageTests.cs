using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using Jornada.Contracts;
using Jornada.Linkage.Runner;

namespace Jornada.Tests.Unit;

public sealed partial class V9ControlledDevFullSqlR1Tests
{
    [Test, Explicit("Inventário local dos quatro recortes IBGE nas 360 versões seladas")]
    public void CheckEngineeringMarginalCoverage()
    {
        BuildEngineeringMarginals(false);
    }

    [Test, Explicit("Paridade local com a política nominal do vencedor, sem publicação")]
    public void VerifyEngineeringAbstentionCoverage()
    {
        BuildEngineeringMarginals(true);
    }

    private static void BuildEngineeringMarginals(bool abstain)
    {
        var observations = new List<IdentityObservation>();
        var root = Path.GetFullPath(Environment.GetEnvironmentVariable("JORNADA_THRESHOLD_CONTROL_OUTPUT")!);
        var input = Path.Combine(root, "input");
        var reference = Path.GetFullPath(Environment.GetEnvironmentVariable("JORNADA_IBGE_REFERENCE")!);
        using var seal = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(input, "sealed.json")));
        var cuts = seal.RootElement.GetProperty("cuts").EnumerateArray().ToArray();
        var hashes = seal.RootElement.GetProperty("proof").GetProperty("orderedPackages").EnumerateArray().ToArray();
        Assert.That(cuts.Length, Is.EqualTo(16));
        Assert.That(hashes.Length, Is.EqualTo(16));
        var tokens = Enumerable.Range(0, 4).Select(_ => new List<string>()).ToArray();
        int versions = 0;
        for (int i = 0; i < cuts.Length; i++)
        {
            var cut = cuts[i];
            Assert.That(cut.GetProperty("ordinal").GetInt32(), Is.EqualTo(i + 1));
            var name = cut.GetProperty("file").GetString()!;
            Assert.That(Path.GetFileName(name), Is.EqualTo(name));
            using var file = File.OpenRead(Path.Combine(input, "packages", name));
            Assert.That(Convert.ToHexStringLower(SHA256.HashData(file)), Is.EqualTo(hashes[i].GetString()));
            file.Position = 0;
            using var zip = new ZipArchive(file);
            using var rows = new StreamReader(zip.GetEntry("pessoas.jsonl")!.Open());
            int count = 0;
            while (rows.ReadLine() is string line)
            {
                using var json = JsonDocument.Parse(line);
                string? Value(string key) => json.RootElement.TryGetProperty(key, out var field) ? field.GetString() : null;
                var birth = Value("dataNascimento");
                observations.Add(new(null, "SEM_CPF", Value("nomeCompleto"),
                    birth == null ? null : DateOnly.ParseExact(birth, "yyyy-MM-dd", System.Globalization.CultureInfo.InvariantCulture), Value("nomeMae")));
                for (int slot = 0; slot < 4; slot++)
                {
                    var field = slot < 2 ? "nomeCompleto" : "nomeMae";
                    var value = json.RootElement.TryGetProperty(field, out var v) ? v.GetString() : null;
                    var token = V9NominalTfTermCoverage.UnitToken(value, slot % 2 == 0 ?
                        NominalFrequencyUnitV9.FirstName : NominalFrequencyUnitV9.LastContentSurname);
                    if (token != null) tokens[slot].Add(token);
                }
                count++;
            }
            Assert.That(count, Is.EqualTo(cut.GetProperty("versions").GetInt32()));
            versions += count;
        }
        Assert.That(versions, Is.EqualTo(360));
        var counts = tokens.Select(x => x.Distinct().ToDictionary(t => t, _ => 0L)).ToArray();
        var totals = new long[4];
        using var manifest = JsonDocument.Parse(File.ReadAllBytes(Path.Combine(reference, "projection-manifest.json")));
        foreach (var source in manifest.RootElement.GetProperty("files").EnumerateArray())
        {
            var kind = source.GetProperty("kind").GetString();
            if (kind is not ("MUNICIPIO" or "BRASIL_SEXO" or "BRASIL_TOTAL")) continue;
            using var file = File.OpenRead(Path.Combine(reference, source.GetProperty("path").GetString()!));
            Assert.That(Convert.ToHexString(SHA256.HashData(file)), Is.EqualTo(source.GetProperty("sha256").GetString()));
            file.Position = 0;
            using var rows = new StreamReader(new GZipStream(file, CompressionMode.Decompress));
            while (rows.ReadLine() is string line)
            {
                using var json = JsonDocument.Parse(line);
                var row = json.RootElement;
                string? Field(string key) => row.GetProperty(key).GetString();
                if (Field("periodoNascimento") != "TODOS") continue;
                var slot = (Field("escopoGeografico"), Field("ufCodigo"), Field("municipioCodigo"), Field("sexo"), Field("tipo"), kind) switch
                {
                    ("MUNICIPIO","35","3550308","TODOS","NOME","MUNICIPIO") => 0,
                    ("MUNICIPIO","35","3550308","TODOS","SOBRENOME","MUNICIPIO") => 1,
                    ("BRASIL","00","0000000","FEMININO","NOME","BRASIL_SEXO") => 2,
                    ("BRASIL","00","0000000","TODOS","SOBRENOME","BRASIL_TOTAL") => 3,
                    _ => -1
                };
                if (slot < 0) continue;
                long n = row.GetProperty("frequencia").GetInt64();
                if (n <= 0) throw new InvalidDataException("Frequência publicada inválida");
                totals[slot] += n;
                var term = IdentityComparison.NormalizeText(Field("valor"));
                if (term != null && counts[slot].ContainsKey(term)) counts[slot][term] += n;
            }
        }
        for (int slot = 0; slot < 4; slot++)
            TestContext.Out.WriteLine($"slot={slot} termos={counts[slot].Count} semPublicacao={counts[slot].Values.Count(n => n == 0)} ocorrenciasCorpus={tokens[slot].Count} ocorrenciasSemPublicacao={tokens[slot].Count(t => counts[slot][t] == 0)} denominadorIBGE={totals[slot]}");
        const string prior = "3f0ef5f3ce22063dd0f2e467a2aff6ba93970a50addc1240ca50ef47f90714d3";
        var original = V9ValidatedOperationalModelFile.ReadPinnedAsync(
            Path.Combine(root, V9ValidatedOperationalModelFile.FileName(prior))).GetAwaiter().GetResult();
        Assert.That(original.ContentSha256, Is.EqualTo(prior));
        var manifestSha = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(Path.Combine(reference, "projection-manifest.json"))));
        Assert.That(manifestSha, Is.EqualTo("937d320a7e997c7166783ab6621609083f2f60c0994dc1dba3ac4b4011db8af0"));
        var units = original.Payload.UnitTfCalibrations!.Select(s =>
        {
            int slot = (s.Side == CompositeNominalTfSideV9.Person ? 0 : 2)
                + (s.Unit == NominalFrequencyUnitV9.FirstName ? 0 : 1);
            var old = s.Calibration!;
            var frequencies = counts[slot].Where(x => x.Value > 0).ToDictionary(x => x.Key,
                x => Math.Round((decimal)x.Value / totals[slot], 12, MidpointRounding.ToEven));
            var scope = slot < 2 ? "SP_3550308_TODOS" : slot == 2 ? "BR_FEMININO" : "BR_TODOS";
            var frame = $"IBGE_PUBLISHED:CENSO2022_NOMES_BRASIL_V1:{manifestSha}:{scope}";
            return s with { Calibration = old with { Frequencies = frequencies,
                Reference = old.Reference with { PopulationFrameFingerprint = frame } } };
        }).ToArray();
        var candidate = V9FittedSnapshot.Create(original.Payload with { UnitTfCalibrations = units });
        TestContext.Out.WriteLine($"fixtureCandidata={candidate.ContentSha256}");
        if (abstain)
        {
            Assert.That(candidate.ContentSha256, Is.EqualTo("a51c0d318fa2f31a49ae34333f81a7837a044d335714719cd7ba302e6fbc3dd2"));
            var aligned = V9FittedSnapshot.Create(candidate.Payload with { UnpublishedTermPolicy = V9TfUnpublishedTermPolicyV9.AbstainCandidate });
            Assert.That(aligned.ContentSha256, Is.EqualTo("eb07231bad9e5fe065b83541e0d526ba235d3deb5e562ed35e66fd1e5492aa09"));
            var model = V9OperationalSqlModelConverter.ModelIdFromWinnerSha(aligned.ContentSha256);
            var targets = observations.Select((o, i) => new V9SnapshotCandidate(
                new Guid(i + 1, 0, 0, new byte[8]), o.NomeCompleto, o.DataNascimento, o.NomeMae)).ToArray();
            long scored = 0, withheld = 0;
            foreach (var source in observations)
            {
                var ranked = aligned.RankPreview(source, targets).Select(r => r.PessoaUuid).ToHashSet();
                foreach (var target in targets)
                {
                    var missing = units.Any(unit =>
                    {
                        bool person = unit.Side == CompositeNominalTfSideV9.Person;
                        return V9NominalTfTermCoverage.MissingPublishedFrequency(unit.Unit,
                            person ? source.NomeCompleto : source.NomeMae,
                            person ? target.FullName : target.MotherName, unit.Calibration!.Frequencies);
                    });
                    Assert.That(ranked.Contains(target.PersonUuid), Is.EqualTo(!missing));
                    if (!missing)
                    {
                        scored++;
                        continue;
                    }
                    var result = V9ControlledDevSecureEvidenceScore.Score(aligned, model, source,
                        [target.PersonUuid], [new(1, 1, target)]);
                    Assert.That(result.EvidenceReceipt.CandidatePeople, Is.EqualTo(1));
                    Assert.That(result.EvidenceReceipt.ComparedRecords, Is.EqualTo(1));
                    Assert.That(result.EvidenceReceipt.ScoreableRecords, Is.Zero);
                    Assert.That(result.EvidenceReceipt.PeopleWithoutScoreableEvidence, Is.EqualTo(1));
                    Assert.That(result.Decision.Motivo, Is.EqualTo(V9ControlledDevSecureEvidenceScore.NoSecureEvidence));
                    Assert.That(result.Decision.PessoaUuidResolvido, Is.Null);
                    withheld++;
                }
            }
            Assert.That(scored + withheld, Is.EqualTo(360L * 360));
            Assert.That(withheld, Is.Positive);
            var output = Path.Combine(root, "abstain-control");
            var path = Path.Combine(output, V9ValidatedOperationalModelFile.FileName(aligned.ContentSha256));
            if (!File.Exists(path))
                V9ValidatedOperationalModelFile.ExportAsync(aligned, output).GetAwaiter().GetResult();
            Assert.That(V9ValidatedOperationalModelFile.ReadPinnedAsync(path).GetAwaiter().GetResult().ContentSha256, Is.EqualTo(aligned.ContentSha256));
            TestContext.Out.WriteLine($"controleAbstencao={aligned.ContentSha256} paresDirigidos={scored + withheld} pontuados={scored} abstidos={withheld}");
            return;
        }
        Assert.That(totals.All(n => n > 0) && counts.All(c => c.Count > 0 && c.Values.All(n => n > 0)), Is.True,
            "Cobertura insuficiente nas marginais compatíveis da referência congelada.");
    }
}
