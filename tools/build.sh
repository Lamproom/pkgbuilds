#!/usr/bin/env bash
# Builds packages the way a user's machine would and checks them: the
# .SRCINFO is makepkg's own, the checksums match, and every command in the
# package reports the packaged version. Run it as a user, not root.
#
#   tools/build.sh [--install] [package...]    default: every package
#
# --install then installs them together with pacman (for a container: it
# proves the dependencies resolve and the lamproom package takes them all).
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
install=0
[[ ${1:-} == --install ]] && { install=1; shift; }
pkgs=("$@")
((${#pkgs[@]})) || pkgs=(lamproom*/)
work="$(mktemp -d "${TMPDIR:-/tmp}/lamproom-build.XXXXXX")"
trap 'rm -rf "$work"' EXIT
export PKGDEST="$work/out" SRCDEST="$work/src"
mkdir -p "$PKGDEST" "$SRCDEST"

build() {
  local p="${1%/}" log="$work/${1%/}.log"
  cp -R "$p" "$work/$p"
  cd "$work/$p"
  if ! makepkg --printsrcinfo | diff - .SRCINFO >"$log"; then
    echo "error: $p/.SRCINFO is not what makepkg prints" >>"$log"
    return 1
  fi
  makepkg --nodeps --noconfirm >>"$log" 2>&1
}
pids=()
for p in "${pkgs[@]}"; do build "$p" & pids+=($!); done
bad=0
for i in "${!pids[@]}"; do
  p="${pkgs[$i]%/}"
  if wait "${pids[$i]}"; then echo "built $p"; else echo "error: $p" >&2; tail -20 "$work/$p.log" >&2; bad=1; fi
done
((bad == 0)) || exit 1

((install)) || exit 0
sudo pacman -U --noconfirm "$PKGDEST"/*.pkg.tar.zst
while read -r name version; do
  [[ $name == lamproom ]] && continue
  while read -r bin; do
    [[ $bin == *-board || $bin == *-dialog ]] && {
      # These open windows, so only check that their libraries are there.
      # broker-board's are optional (Signal Box).
      [[ $bin == */broker-board ]] && continue
      ! ldd "$bin" | grep 'not found' || { echo "error: $bin misses a library" >&2; bad=1; }
      continue
    }
    got="$("$bin" --version 2>&1 | head -1)"
    [[ " $got " == *" ${version%-*} "* ]] || { echo "error: $bin says '$got', the package is $version" >&2; bad=1; }
  done < <(pacman -Qlq "$name" | grep '^/usr/bin/.')
  echo "checked $name $version"
done < <(pacman -Q | grep '^lamproom')
exit "$bad"
