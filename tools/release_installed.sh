#!/bin/bash
# Installed-package tests for Spreadsheet in every test machine:
#   release_installed.sh VERSION [display]
# First bpss-sheet installed over the last release under the old name (which it removes), then a
# clean install on its own; then every audit against the installed app, the desktop-theme run,
# and on 24.04 the same under Wayland.
V=$1; D=${2:-98}
SUITE=${SUITE:-/home/claude/bpss-suite}
OLD=${OLD_DEB:-/home/claude/suite-debs/folio-sheet_0.24.0_amd64.deb}   # the last release under the old name
[ -f "$OLD" ] || echo "FAIL no earlier release to install over"
echo "installing over: $(basename "${OLD:-none}")"
/home/claude/mounts.sh
for m in ${MACHINES:-/srv/jammy /srv/nolo /srv/noble}; do
  cp /home/claude/out/bpss-sheet_${V}_amd64.deb $m/tmp/
  [ -f "$OLD" ] && cp "$OLD" $m/tmp/old-sheet.deb
  echo "== over the old package, in $m"
  flock /home/claude/.dpkg.lock chroot $m bash -c "export DEBIAN_FRONTEND=noninteractive
    dpkg -r bpss folio-studio >/dev/null 2>&1   # the suite's package list would block this
    dpkg -r bpss-sheet folio-sheet folio-sheets >/dev/null 2>&1
    if [ -f /tmp/old-sheet.deb ]; then dpkg -i /tmp/old-sheet.deb >/dev/null 2>&1 || apt-get -y -f install >/dev/null 2>&1; fi
    echo \"before: \$(dpkg-query -W -f='\${Package} \${Version}' folio-sheet 2>/dev/null)\"
    apt-get install -y --no-install-recommends /tmp/bpss-sheet_${V}_amd64.deb >/tmp/up.log 2>&1 || echo 'FAIL install (see /tmp/up.log)'
    [ \"\$(dpkg-query -W -f='\${Version}' bpss-sheet)\" = \"${V}\" ] || echo 'FAIL the new version is not the one installed'
    dpkg -l folio-sheet folio-sheets 2>/dev/null | grep -q '^ii' && echo 'FAIL the old package is still installed' || echo 'old package removed: ok'
    echo \"command: \$(bpss-sheet --version)\"
    [ -f /usr/share/applications/org.bpss.Sheet.desktop ] && echo 'desktop file: ok' || echo 'desktop file: FAIL'
    echo '== clean install'
    dpkg -r bpss-sheet >/dev/null 2>&1
    apt-get install -y --no-install-recommends /tmp/bpss-sheet_${V}_amd64.deb >/tmp/clean.log 2>&1 || echo 'FAIL clean install (see /tmp/clean.log)'
    echo \"command: \$(bpss-sheet --version)\""
  rm -rf $m/tmp/fsi; mkdir -p $m/tmp/fsi; cp -r /home/claude/bpss-sheet/tests $m/tmp/fsi/
  echo "== installed in $m"
  chroot $m bash -c "cd /tmp/fsi; sed -i 's|^cd /tmp/fs$|cd /tmp/fsi|' tests/run_all.sh; DISPLAY=:$D bash tests/run_all.sh --installed 2>&1 | grep -v dbind; DISPLAY=:$D bash tests/theme_run.sh --installed 2>&1 | grep -E '^-- |FAIL|checks,|Traceback'"
  if [ "$m" = /srv/noble ]; then
    echo "== Wayland in $m"
    cp $SUITE/tests/wl.sh $m/tmp/wl.sh
    chroot $m bash -c "cd /tmp/fsi; export DISPLAY=:$D; for t in tests/*_audit.py tests/command_walk.py; do /tmp/wl.sh bash tests/run_all.sh --installed \$t 2>&1 | grep -v dbind; done; /tmp/wl.sh bash tests/theme_run.sh --installed 2>&1 | grep -E '^-- |FAIL|checks,|Traceback'"
  fi
done
