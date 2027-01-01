# Device patches (2027-01-01 checkpoint)

All patch scripts verify the exact original SHA-256 before patching and verify
the resulting SHA-256. Run them on a copy of the stock file, then install the
output at the path listed below.

No proprietary binaries are stored in this repository; reproduce them from the
files already on the device with these scripts.

## 1. `patch-libaalcamera.py`

```sh
python3 patch-libaalcamera.py libaalcamera.so.orig libaalcamera.so.patched
# install to:
# /usr/lib/aarch64-linux-gnu/qt5/plugins/mediaservice/libaalcamera.so
```

- Original SHA-256: `2369e1826f59c982d452d55342ff3cb099834052f64b6cb9318f8d7fd513c69c`
- Patched SHA-256: `bb4a8f7d33b7df2f6d05ecf47f116228e5d197fc10fdbf03e9a0507880cde1e5`
- Effect: MediaRecorder audio sample rate `96000 -> 48000` Hz.

## 2. `patch-libmmcamera2_stats.py`

```sh
python3 patch-libmmcamera2_stats.py libmmcamera2_stats_modules.so.orig libmmcamera2_stats_modules.so.patched
# install to Halium overlay:
# /usr/share/halium-overlay/vendor/lib/libmmcamera2_stats_modules.so
```

- Original SHA-256: `6fa05096de339727ac4a6737fda90900779584202bc78c745e459acbabfcf88d`
- Patched SHA-256: `a158c6ee3b7780ee7a6c247cc548adb84ec30594ba73296c410fb9283982079f`
- Effect: `dmbr_aec_calculate` returns 0 immediately; avoids camera-provider
  SIGSEGV on video start (DMBR feature sacrificed).

## 3. `patch-libaudioclient.py`

```sh
python3 patch-libaudioclient.py libaudioclient.so.orig libaudioclient.so.patched
# install to Halium overlay:
# /usr/share/halium-overlay/system/lib64/libaudioclient.so
```

- Original SHA-256: `4379c60284ca9f92a1b7a5fe1b00bfcb0830dcc25ae6dd055e9b71961958f6d7`
- Patched SHA-256: `663080ff12b208b1e1c556505a3400a1a7d555628c25463c7b620801c2d289a7`
- Effect: `AudioSystem::releaseAudioSessionId` returns immediately; avoids the
  AudioSystem global-lock deadlock caused by the missing `media.audio_flinger`
  service in Halium.

The overlay files under `/usr/share/halium-overlay/` are bind-mounted at boot by
`/usr/libexec/lxc-android-config/mount-halium-overlay`, so these patches survive
reboots (unlike a temporary bind mount or manual `/vendor` edit).

## 4. Torchlight config files

- `files/99-lavender-leds.rules` -> `/etc/udev/rules.d/99-lavender-leds.rules`
  (and persistent `/userdata/system-data/etc/udev/rules.d/99-lavender-leds.rules`)
- `files/lavender.yaml` -> `/etc/deviceinfo/devices/lavender.yaml`

These make the LED sysfs brightness attributes writable by `phablet` and point
DeviceInfo at the flashlight/switch nodes used by `ayatana-indicator-power`.

## 5. First-boot Wizard freeze — `lomiri-systemd-wrapper`

`files/lomiri-systemd-wrapper` installs to `/usr/libexec/lomiri-systemd-wrapper`
(mode `0755`). It adds:

```sh
export DISPLAY="${DISPLAY:-:0}"
```

Without `DISPLAY`, Lomiri's nested Mir server uses logind/VT session management
on first boot (`mirserver: Using logind for session management`) and touch
input does not reach the Wizard, leaving it frozen on the language page. With
`DISPLAY` set, it logs `mirserver: Not trying logind: "DISPLAY" is set and X
need not have claimed the VT` and input works.

Install:

```sh
install -m 0755 files/lomiri-systemd-wrapper /usr/libexec/lomiri-systemd-wrapper
```

## 6. Default password (rootfs)

`files/extrausers-shadow` contains the empty-password `phablet` entry:

```text
phablet::20819:0:99999:7:::
```

Apply it to a rootfs image with `../scripts/rootfs-empty-password.sh
/path/to/rootfs.img`. With the empty default and no `wizard-has-run` marker,
the Lomiri first-run Wizard lets the user set their own passcode/password.

## Current limitation

After these patches, video recording starts and records audio, but the OMX
hardware video encoder still rejects the first frame (`msm_vidc: Failed to qbuf,
-22`). See `../docs/CHECKPOINT-2027-01-01.md` for the remaining investigation.
