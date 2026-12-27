"""Build-only observer. Apply the accepted Runner Silver overlay to the unchanged batch kernel."""
import hashlib
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import decision_profile1931 as runner


def write(out):
    def source(name, digest):
        data = (ROOT / runner.SILVER.parent / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name)
        return data

    out.mkdir(parents=True, exist_ok=True)
    replace = runner.replace
    replay = runner.overlays(ROOT, True)[runner.SILVER]
    replay = replace(replay, 'partition == "DEV" && ExperimentalG4.Excludes(',
                     'partition == "DEV" && BatchCapture.G4 && ExperimentalG4.Excludes(')
    replay = replace(replay, 'source => snapshot.RankPreview(', '''source => {
            BatchCapture.Begin(source.ObservationId);
            var values = snapshot.RankPreview(''')
    replay = replace(replay, 'x.MotherName)).ToArray()));', '''x.MotherName)).ToArray());
            BatchCapture.End(neighbors[source.ObservationId], values, byId);
            return values;
        });''')
    (out / runner.SILVER.name).write_bytes(replay)
    scorer = source('FellegiSunterScoring.cs', 'a3004f941cfcd58fe5a6f2445932801cc9642e0903b3982733b764c8c0c837c2')
    scorer = replace(scorer, 'captureBreakdown: false,', 'captureBreakdown: BatchCapture.Active,')
    scorer = replace(scorer, 'return ToContractScore(raw.Score);', '''if (BatchCapture.Active)
        {
            var personPart = CompositeNominalTfPreviewEvaluatorV9.Calculate(selected.Person, selected.Mother,
                leftPersonName, rightPersonName, leftMotherName, rightMotherName, personTf);
            var motherPart = CompositeNominalTfPreviewEvaluatorV9.Calculate(selected.Person, selected.Mother,
                leftPersonName, rightPersonName, leftMotherName, rightMotherName, motherTf);
            BatchCapture.Terms(raw.PriorLogOdds, selected.LogLikelihoodRatio,
                personPart, motherPart, adjustment - (personPart + motherPart),
                raw.Contributions!.Skip(1).Sum(x => x.LogLikelihoodRatio));
        }
        return ToContractScore(raw.Score);''')
    (out / 'FellegiSunterScoring.cs').write_bytes(scorer)
    policy = source('ProbabilisticLinkagePolicy.cs', '3c34463e291ef5a12afd19f3e5c27463a7c5a1b7ffc6b49585fa2dfcec548ce1')
    at = 'var score = FellegiSunterScoring.CalculateFrozenCompositeNominalV9BilateralPreviewScore('
    (out / 'ProbabilisticLinkagePolicy.cs').write_bytes(replace(
        policy, at, 'BatchCapture.Target(candidate.PessoaUuid);\n            ' + at))


if __name__ == "__main__":
    write(ROOT / 'tools/Scale1931/obj/batch')
