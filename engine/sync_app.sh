#!/bin/bash
# copy the app + tests + fresh engine into the chroot at /tmp/fs
rm -rf /srv/jammy/tmp/fs; mkdir -p /srv/jammy/tmp/fs
cp -r /home/claude/bpss-sheet/app /home/claude/bpss-sheet/tests /home/claude/bpss-sheet/packaging /srv/jammy/tmp/fs/
cp /srv/jammy/src/fse/target/release/libbpss_sheet_core.so /srv/jammy/tmp/fs/app/bpss_sheet_core.so
