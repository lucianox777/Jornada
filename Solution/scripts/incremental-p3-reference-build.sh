#!/usr/bin/env bash
# Only the test entry point and read-only census are shared with the frozen P1.
set -euo pipefail
control=$(git rev-parse --show-toplevel)
reference=a3f2e8eca9578483bcf699ac943846e4881c6e44
dest=${1:?fresh worktree required}
[[ ! -e "$dest" && "$(git rev-parse "$reference:Solution/src")" == aa914bf746628d14b55f3a9c6b49e6245697761b ]]
git merge-base --is-ancestor "$reference" HEAD
git worktree add --quiet --detach "$dest" "$reference"
cd "$dest/Solution"
[[ "$(git rev-parse HEAD:Solution/database)" == de5782ea447bc57a400db6b8c2e5d7cb538bf74a ]]
for f in scripts/incremental_p3_retrieval.py scripts/incremental_p3_index.py scripts/incremental_p3_gold.py scripts/incremental_p3_validity.py scripts/incremental_p3_progress.py scripts/incremental_p3_pair_state.py scripts/incremental_p3_baseline.py \
         scripts/incremental-p1-individual-baseline.json scripts/incremental-p3-causal-baseline.json \
         scripts/incremental_source_baseline.py scripts/incremental_p3_causal.py scripts/v9-incremental-repeat.py \
         scripts/v9_corpus_parity.py scripts/incremental_paired_2011.py scripts/incremental-local-first-cut.py \
         tests/Jornada.Integration.Tests/IncrementalRankProbe.cs tests/Jornada.Integration.Tests/IncrementalCausalProjection.cs tests/Jornada.Integration.Tests/IncrementalLocalRehearsal.cs; do
  cp "$control/Solution/$f" "$f"
done
git diff --quiet HEAD -- src database
dotnet restore Jornada.sln --locked-mode
dotnet build Jornada.sln -c Release --no-restore
probe=tests/Jornada.Integration.Tests
dotnet build "$probe/Jornada.Integration.Tests.csproj" -c Release --no-restore --no-dependencies \
  -p:IncrementalRankProbe=true -p:DefineConstants=INCREMENTAL_RANK_PROBE%3BINCREMENTAL_P1_REFERENCE
cmp src/Jornada.Linkage.Runner/bin/Release/net10.0/Jornada.Linkage.Runner.dll \
    "$probe/bin/Release/net10.0/Jornada.Linkage.Runner.dll"
