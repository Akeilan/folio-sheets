#!/bin/sh
# Builds bpss-sheet_<version>_amd64.deb from this tree. Installing it removes the package it
# replaces (folio-sheet, and folio-sheets before that); the first start copies the settings over.
# Python UI is source (app/); the Rust engine is built from engine/ (engine/build.sh).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
VERSION="$(sed -n 's/^Version: //p' "$HERE/packaging/DEBIAN/control")"
OUT="${1:-$HERE}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
cp -a "$HERE/packaging/root/." "$STAGE/"
mkdir -p "$STAGE/usr/lib/bpss-sheet"
cp -a "$HERE/app/bpss_sheet" "$STAGE/usr/lib/bpss-sheet/"
find "$STAGE/usr/lib/bpss-sheet" -name '__pycache__' -prune -exec rm -rf {} +
ENGINE="${BPSS_SHEET_ENGINE:-$HERE/engine/out/bpss_sheet_core.so}"
[ -f "$ENGINE" ] || { echo "no engine at $ENGINE: run engine/build.sh" >&2; exit 1; }
# The engine is a built binary and the data it needs is compiled into it (geo.rs include_str!s
# data/maps.txt). A package built from an engine older than its own source ships work that was
# written weeks ago and never reached anyone: S3-14's provinces sat in the data for five days
# while every package carried an engine from before them. Refuse it rather than ship it.
STALE="$(find "$HERE/engine/src" "$HERE/engine/data" "$HERE/engine/Cargo.toml" -newer "$ENGINE" 2>/dev/null | head -5)"
[ -z "$STALE" ] || { echo "the engine binary is older than its own source:" >&2
  echo "$STALE" | sed 's#^#  #' >&2
  echo "run engine/build.sh first (or set BPSS_SHEET_ENGINE)" >&2; exit 1; }
install -m 644 "$ENGINE" "$STAGE/usr/lib/bpss-sheet/bpss_sheet_core.so"
install -m 644 "$HERE/NOTICE" "$STAGE/usr/share/doc/bpss-sheet/NOTICE"
mkdir -p "$STAGE/DEBIAN"
cp "$HERE/packaging/DEBIAN/"* "$STAGE/DEBIAN/"
chmod 755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm" "$STAGE/DEBIAN/postrm"
dpkg-deb --root-owner-group --build -Zxz "$STAGE" "$OUT/bpss-sheet_${VERSION}_amd64.deb"
echo "Built $OUT/bpss-sheet_${VERSION}_amd64.deb"
