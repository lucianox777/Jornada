#!/usr/bin/env bash
set -euo pipefail
tool="$PWD/tools/Scale1931"
python3 "$tool/instrument.py"
# A separate build tree for the diagnostic Core, including obj and reference assemblies.
dotnet build src/Jornada.Linkage.Core -c Release -p:RestoreLockedMode=true \
  -p:CustomAfterMicrosoftCommonTargets="$tool/Batch.targets" --artifacts-path "$tool/obj/private"
dotnet build "$tool" -c Release
