#!/bin/bash
# Set the default phablet password in an Ubuntu Touch rootfs ext4 image to empty.
# With an empty password and no wizard-has-run marker, the Lomiri first-run
# Wizard shows its Lock Screen page and lets the user set their own passcode/password.
#
# Requires e2fsprogs (debugfs, e2fsck). Usage:
#   ./rootfs-empty-password.sh /path/to/rootfs.img
set -euo pipefail
IMG="${1:?usage: $0 ROOTFS.IMG}"
[ -f "$IMG" ] || { echo "image not found: $IMG" >&2; exit 1; }
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
printf 'phablet::20819:0:99999:7:::\n' > "$TMP"

debugfs -w -R 'rm /var/lib/extrausers/shadow' "$IMG" >/dev/null
debugfs -w -R "write $TMP /var/lib/extrausers/shadow" "$IMG" >/dev/null
debugfs -w -R 'set_inode_field /var/lib/extrausers/shadow mode 0100640' "$IMG" >/dev/null
debugfs -w -R 'set_inode_field /var/lib/extrausers/shadow uid 0' "$IMG" >/dev/null
debugfs -w -R 'set_inode_field /var/lib/extrausers/shadow gid 42' "$IMG" >/dev/null
e2fsck -fy "$IMG" >/dev/null

echo "updated $IMG:"
debugfs -R 'cat /var/lib/extrausers/shadow' "$IMG" 2>/dev/null
