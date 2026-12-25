#!/bin/sh
set -eu
cd "$(dirname "$0")"
root="$PWD"
build="$(mktemp -d)"
trap 'rm -rf "$build"' EXIT
mkdir -p "$build/ZeroEqTheta"
export LEAN_PATH="$build"
lean --version
for f in *.lean ZeroEqTheta/C*.lean ZeroEqTheta/Rel*.lean ZeroEqTheta/Part*.lean ZeroEqTheta/W4R*.lean ZeroEqTheta/W4A*.lean; do
  echo "Checking $f"
  lean -DwarningAsError=true -o "$build/${f%.lean}.olean" "$f"
done
