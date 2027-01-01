# Helper scripts

The device password is intentionally **not** stored in this repository.

## `phone_root.sh.example`

Sanitized SSH helper used to run commands on the phone over RNDIS. Set
`PHONE_PASSWORD` in the environment (or use an SSH key):

```sh
export PHONE_PASSWORD='...'
PHONE_IP=10.42.0.1 SSH_PORT=2222 ./phone_root.sh <<'EOF'
uname -r
EOF
```

The device uses `phablet@10.42.0.1` on port `2222` while RNDIS is active; USB
mode changes (for example MTP) can drop RNDIS/SSH.

## `rootfs-empty-password.sh`

Sets `/var/lib/extrausers/shadow` in an ext4 Ubuntu Touch rootfs image to
`phablet::20819:0:99999:7:::` (empty default password, mode 0640 root:shadow),
then runs `e2fsck -fy`. Requires `debugfs`/`e2fsck`.

```sh
./rootfs-empty-password.sh /home/maf/lavender-ut/images/rootfs.img
```

## Kernel build reminder

```sh
cd /home/maf/lavender-ut && CC=clang LD=ld.lld \
  PATH="/home/maf/lavender-ut/workdir/downloads/linux-x86/clang-r450784e/bin:/home/maf/lavender-ut/workdir/downloads/aarch64-linux-android-4.9/bin:/home/maf/lavender-ut/workdir/downloads/arm-linux-androideabi-4.9/bin:$PATH" \
  ./build.sh -k
```

Copy `workdir/tmp/partitions/boot.img` to `out/boot.img` and `images/boot.img`.
