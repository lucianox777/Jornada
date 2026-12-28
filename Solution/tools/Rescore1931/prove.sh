#!/usr/bin/env bash
# From Solution, after building both projects in Release. Input is a directory
# containing the original ten ZIPs from dados-sinteticos-52206547812.
set -euo pipefail
input=$(realpath "$1")
work=$(realpath -m "$2")
mkdir -p "$work"
tool="$PWD/tools/Rescore1931"
bin="$tool/bin/Release/net10.0/Rescore1931.dll"
(cd "$input" && sha256sum --check "$tool/inputs.sha256")
for i in {0..9}; do
  size=$((25000 << (i / 2)))
  seed=202612270$i
  root="$work/$seed"
  mkdir "$root"
  unzip -q "$input/batch-$size-$seed.zip" -d "$root"
  (cd "$root" && sha256sum --check SHA256SUMS)
  profiles=(SP_DECADE_TWINS_V1)
  case "$size" in
    25000|100000|400000) profiles+=(demographic-primary) ;;
  esac
  for profile in "${profiles[@]}"; do
    dest="$root/$profile-obs"
    bash "$tool/observations.sh" "$profile" "$size" "$seed" "$dest" > "$root/$profile.log"
    (cd "$dest" && dotnet "$bin" prove "$root/$profile" "$dest/observacoes.csv")
  done
done
