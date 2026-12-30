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
export PKGDEST="$work/out"
mkdir -p "$PKGDEST"

build() {
  local p="${1%/}" log="$work/${1%/}.log" src="$work/src-${1%/}" attempt
  cp -R "$p" "$work/$p"
  mkdir -p "$src"
  cd "$work/$p"
  if ! makepkg --printsrcinfo | diff - .SRCINFO >"$log"; then
    echo "error: $p/.SRCINFO is not what makepkg prints" >>"$log"
    return 1
  fi
  # Arch/bash 5.3 can hit a process-substitution reaping race in
  # /usr/share/makepkg/source/file.sh ("wait: pid ... is not a child of this shell")
  # or a transient download error. Retry only those cases with an isolated SRCDEST.
  for attempt in 1 2 3; do
    : >"$log.attempt"
    if SRCDEST="$src" makepkg --nodeps --noconfirm >>"$log.attempt" 2>&1; then
      cat "$log.attempt" >>"$log"
      rm -f "$log.attempt"
      return 0
    fi
    cat "$log.attempt" >>"$log"
    if ((attempt < 3)) && grep -Eq 'is not a child of this shell|Failure while downloading' "$log.attempt"; then
      rm -f "$src"/*.part
      sleep 2
      continue
    fi
    rm -f "$log.attempt"
    return 1
  done
}
max_jobs="$(nproc 2>/dev/null || echo 4)"
((max_jobs > 4)) && max_jobs=4
declare -A pid_pkg=()
bad=0
reap_one() {
  local pid="" rc=0 p
  wait -n -p pid || rc=$?
  [[ -n $pid ]] || return 0
  p="${pid_pkg[$pid]:-unknown}"
  unset 'pid_pkg[$pid]'
  if ((rc == 0)); then
    echo "built $p"
  else
    echo "error: $p" >&2
    tail -20 "$work/$p.log" >&2
    bad=1
  fi
}
for p in "${pkgs[@]}"; do
  p="${p%/}"
  while ((${#pid_pkg[@]} >= max_jobs)); do
    reap_one
  done
  build "$p" &
  pid_pkg[$!]="$p"
done
while ((${#pid_pkg[@]} > 0)); do
  reap_one
done
((bad == 0)) || exit 1

((install)) || exit 0
sudo pacman -U --noconfirm "$PKGDEST"/*.pkg.tar.zst
while read -r name version; do
  [[ $name == lamproom ]] && continue
  while read -r bin; do
    [[ $bin == *-session ]] && continue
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
