#!/usr/bin/env bash
set -euo pipefail
build_args=()
profile_args=()
if [[ "${JORNADA_E2E_ACCEPTED_2099:-false}" == true ]]; then
  PYTHONPATH=scripts python3 -c 'from e2e_accepted2099 import prepare_profile; prepare_profile()'
  build_args+=(--no-incremental)
  if [[ "${JORNADA_DEV_PROFILE_VERSION:-9.2.0}" == 9.2.0 ]]; then
    profile_args+=("-p:CustomAfterMicrosoftCommonTargets=$PWD/tests/lower38/DevProfileG4.targets")
  fi
else
test "$(git rev-parse HEAD:Solution/src)" = cd15cda528ed329f150d79d92cc6aac750ebc265
fi
# Offline fixtures declare their own modes. Keep the selected campaign mode in
# the parent shell for admission and both real builds, not in this test process.
env -u JORNADA_E2E_ACCEPTED_2099 -u JORNADA_ACCEPTED_2099_CHAIN_ACTIVE -u JORNADA_DEV_PROFILE_VERSION \
  python3 -m unittest discover -s tests/scripts -p 'test_*incremental*.py'
if [[ "$JORNADA_PAIRED_2011" == true ]]; then
  bash scripts/incremental-paired-build.sh 1
  exit 0
fi
dotnet build Jornada.sln -c Release --no-restore "${build_args[@]}" "${profile_args[@]}"
dotnet build tests/Jornada.Integration.Tests/Jornada.Integration.Tests.csproj -c Release --no-restore --no-dependencies -p:IncrementalRankProbe=true "${profile_args[@]}"
