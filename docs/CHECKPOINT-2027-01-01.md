# Checkpoint — 2027-01-01

Xiaomi Redmi Note 7 (`lavender`, SDM660) running Ubuntu Touch 24.04 (Noble),
Halium 13 / Android 13 (API 33), with the custom 4.19 `wintermelon` kernel.

## Verified working at checkpoint

- Boot to Lomiri UI, GPU/ION, touchscreen, manual brightness, rotation and sensors
- Wi-Fi (associate, DHCP, internet) and LTE data connection
- Audio playback (loudspeaker), microphone capture, hardware volume buttons
- 3.5 mm earphone output and hot-plug audio routing
- Camera preview, JPEG photo capture, rear/front camera switching
- Torchlight via `ayatana-indicator-power` after LED udev permissions + DeviceInfo paths (reboot re-test pending)
- MTP file transfer (kept; mass storage intentionally not used)
- Online/offline charging, charging LED, graceful shutdown/reboot
- OrangeFox recovery and backup restore path preserved

## Partial / not working / untested

- **Partial:** camera video (audio records, video track fails), notification LED, battery percentage/energy reporting, hotspot, GPS
- **Not working / blocked:** Bluetooth (deferred by request), fingerprint + RTC (Keymaster `-24` with RTC at 1970; `biometryd` masked), auto-brightness, ADB
- **Untested:** real calls/SMS/MMS/VoLTE, vibration, proximity, hotspot clients, hardware video playback, Waydroid, SD card, factory reset

Status page counts: **22 Working, 5 Partial, 6 Not working, 18 Untested**;
tested-feature score = `(working + 0.5*partial) / tested = 74%`.

## Kernel state

Fork: `https://github.com/kudanilmakantahwu/android_kernel_xiaomi_sdm660_southwest-ng`
Branch: `halium-13-lavender`, HEAD `a832dde160c38ea50e89eb724f414e46a0e76e4c`

Commits on top of upstream:

- `a832dde160` media: ispif: keep the irq enable/disable balanced
- `d9fad1d6ea` configs: lavender: set kernel localversion to wintermelon
- `9f80e45271` ipv4: ignore zero RTA_GATEWAY for IPv4 routes
- `28ed9ae1b2` usb: gadget: f_mtp: reject duplicate MTP function setup
- `339e7b778d` misc: reject double registration of a miscdevice
- `d10e7fa22a` lsm: fix fs_context_parse_param default return value
- `18c6d97b80` configs: add halium.config fragment for Ubuntu Touch

Running kernel: `4.19.325-cip138-st22-wintermelon #13`
Flashed boot image sha256: `b91b898e7100f0a675f34fba43aadd90615bb4c952e24c831faf375abd722eff`

Kernel build command:

```sh
cd /home/maf/lavender-ut && CC=clang LD=ld.lld \
  PATH="/home/maf/lavender-ut/workdir/downloads/linux-x86/clang-r450784e/bin:/home/maf/lavender-ut/workdir/downloads/aarch64-linux-android-4.9/bin:/home/maf/lavender-ut/workdir/downloads/arm-linux-androideabi-4.9/bin:$PATH" \
  ./build.sh -k
```

Copy `workdir/tmp/partitions/boot.img` to `out/boot.img` and `images/boot.img`.

## Default password / first-run Wizard

- The flashable rootfs (`images/rootfs.img`) now has an **empty** `phablet`
  password: `/var/lib/extrausers/shadow` contains
  `phablet::20819:0:99999:7:::` (mode `0640`, root:shadow).
- The rootfs has no `/home/phablet/.config/lomiri/wizard-has-run` marker, so the
  Lomiri first-run Wizard runs on a clean boot. Its Lock Screen page
  (`/usr/share/lomiri/Wizard/Pages/70-passwd-type.qml`) lets the user set their
  own passphrase/passcode, and `Pages.qml` applies it via
  `securityPrivacy.setSecurity(...)` when the Wizard exits.
- The underlying `/userdata/ubuntu.img` shadow was updated the same way in a
  private mount namespace, while the current device's persistent
  `/userdata/system-data/var/lib/extrausers/shadow` still keeps the existing
  development password so SSH/sudo access remains available for the next
  camera debugging session. A clean flash/reset will use the empty default.
- Reproduce on a rootfs image with `scripts/rootfs-empty-password.sh`.

## First-boot Wizard freeze fix (language page)

Fresh boot froze on the Wizard language page. Evidence from the first boot:

```text
lomiri[4681]: mirserver: Using logind for session management
lomiri[4681]: qml: Wizard: Loading page languagePage
... no input reaches the Wizard ...
```

After restarting lightdm/greeter, Lomiri logged:

```text
lomiri[6451]: mirserver: Not trying logind: "DISPLAY" is set and X need not have claimed the VT
lomiri[6451]: mirserver: Not using Linux VT subsystem for session management: Failed to open current VT
```

and touch input worked, allowing the Wizard to complete. On first boot the
Lomiri user service inherited no `DISPLAY`, so its nested Mir server took
logind/VT session management and input was not forwarded to the Wizard.

Fix: `/usr/libexec/lomiri-systemd-wrapper` now sets:

```sh
export DISPLAY="${DISPLAY:-:0}"
```

before `exec lomiri`. This makes the nested Mir server skip logind/VT on first
boot too. Verified after reboot that `/usr/libexec/lomiri-systemd-wrapper` is
active and Lomiri logs:

```text
mirserver: Not trying logind: "DISPLAY" is set and X need not have claimed the VT
mirserver: Not using Linux VT subsystem for session management: Failed to open current VT
```

The patched wrapper is in `patches/files/lomiri-systemd-wrapper` and is also
installed in `images/rootfs.img` and the on-device `/userdata/ubuntu.img`.

## Rootfs image state after fixes

Host `images/rootfs.img` now contains all current rootfs fixes (deviceinfo,
camera/audio overlays, udev rules, systemd masks/units, empty default password,
and the Lomiri wrapper fix). Final sha256 after `e2fsck -fy`:

- `images/rootfs.img`: `dded66ebe92b996e1f5aff4f449aa508fc6a292803672eae758931b8a45745e1`
- `images/boot.img`: `b91b898e7100f0a675f34fba43aadd90615bb4c952e24c831faf375abd722eff`
- `images/system.img`: regenerated sparse image from the updated `rootfs.img`

A clean flash test (fresh `system-data`/`user-data`) was performed; the Wizard
was completed with an empty default password and `wizard-has-run` created after
the greeter fix. Old data is preserved on-device under
`/data/ubuntu.img.bak-20270101-2207`, `/data/system-data.bak-20270101-2207`, and
`/data/user-data.bak-20270101-2207`.

Reproduce on a rootfs image with `scripts/rootfs-empty-password.sh`.

## Rootfs / overlay patches installed on device

### 1. Camera audio sample rate — `libaalcamera.so`

Path on device: `/usr/lib/aarch64-linux-gnu/qt5/plugins/mediaservice/libaalcamera.so`

- Original sha256: `2369e1826f59c982d452d55342ff3cb099834052f64b6cb9318f8d7fd513c69c`
- Patched sha256: `bb4a8f7d33b7df2f6d05ecf47f116228e5d197fc10fdbf03e9a0507880cde1e5`
- Change: `AalMediaRecorderControl::startRecording()` audio sampling rate `96000 -> 48000` Hz
  (`0x280bc` `mov w2, #30464` -> `mov w2, #48000`, and NOP the `movk` at `0x280c8`).
- Script: `patches/patch-libaalcamera.py`

### 2. DMBR AEC crash bypass — `libmmcamera2_stats_modules.so`

Overlay path: `/usr/share/halium-overlay/vendor/lib/libmmcamera2_stats_modules.so`
(target `/vendor/lib/libmmcamera2_stats_modules.so` via `mount-halium-overlay`)

- Original sha256: `6fa05096de339727ac4a6737fda90900779584202bc78c745e459acbabfcf88d`
- Patched sha256: `a158c6ee3b7780ee7a6c247cc548adb84ec30594ba73296c410fb9283982079f`
- Change: `dmbr_aec_calculate` entry at `0xda50` replaced with `movs r0, #0; bx lr`.
  The original crashed with SIGSEGV (null deref at `dmbr_aec_calculate+498` on
  `CAM_AECAWB` when video recording started). The DMBR feature is sacrificed;
  return value is ignored by `aec_port_send_aec_update`.
- Script: `patches/patch-libmmcamera2_stats.py`

### 3. AudioSystem lock deadlock — `libaudioclient.so`

Overlay path: `/usr/share/halium-overlay/system/lib64/libaudioclient.so`
(target `/system/lib64/libaudioclient.so` via `mount-halium-overlay`)

- Original sha256: `4379c60284ca9f92a1b7a5fe1b00bfcb0830dcc25ae6dd055e9b71961958f6d7`
- Patched sha256: `663080ff12b208b1e1c556505a3400a1a7d555628c25463c7b620801c2d289a7`
- Change: `AudioSystem::releaseAudioSessionId` at `0x67344` replaced with `ret`.
  Halium has no `media.audio_flinger` service; the original path calls
  `get_audio_flinger()` while holding AudioSystem's global lock and loops forever,
  permanently blocking subsequent `AudioRecord` creation
  (`get_camera_record_service`). Skipping the session release avoids the deadlock.
- Script: `patches/patch-libaudioclient.py`

### 4. Torchlight persistent config

- `/etc/udev/rules.d/99-lavender-leds.rules` (also persisted under
  `/userdata/system-data/etc/udev/rules.d/99-lavender-leds.rules`):
  chmods LED sysfs brightness nodes to `0666` for `phablet`.
  See `patches/files/99-lavender-leds.rules`.
- `/etc/deviceinfo/devices/lavender.yaml` adds:
  - `FlashlightSysfsPath: "/sys/class/leds/flashlight/brightness"`
  - `FlashlightSwitchPath: "/sys/class/leds/led:switch_0/brightness"`
  See `patches/files/lavender.yaml`.

Note: the rootfs image (`images/rootfs.img`) has **not** been re-synced since
these device changes (except the default-password update above). The persistent
`/userdata/system-data` and rootfs changes are on-device; re-sync
`images/rootfs.img` after the next reboot validation.

## Camera video — remaining failure

Recording now starts and captures a valid audio track, but the video track fails
about 0.8 s after start.

Observed logs:

```text
OMX-VENC: Failed to qbuf (etb) to driver
OMX-VENC: ERROR: ETBProxy: dev_empty_buf failed
OMX-VENC: ERROR: send OMX_ErrorHardware to Client
ACodec  : [OMX.qcom.video.encoder.avc] ERROR(0x80001009)
ACodec  : signalError(omxError 0x80001009, internalError -2147483648)
MPEG4Writer: 0 frames to dump timeStamps in Video track
...
MPEG4Writer: Video track stopped. Status:-1007. Stop source
```

Kernel log:

```text
msm_vidc: err: Failed to qbuf, -22
```

`-22` is `-EINVAL` returned by `vb2_qbuf()` in `msm_vidc_3x/msm_venc.c`
(`msm_venc_qbuf`). The video encoder is `OMX.qcom.video.encoder.avc`; audio uses
`OMX.google.aac.encoder` and works. Stopping the recording returns an error to
the camera app, which shows **“Capture Failed, restarting your device might fix
the problem.”**; the MP4 has an audio track only.

The file also records at `352x288` (audio+video metadata show width=352,
height=288, 30 fps, 2 Mbps). The camera app's persisted video resolutions are
only `240x320` and `352x288` because the legacy camera parameters / libhybris
camera compat layer reports only those supported video sizes. The app selects the
highest available (`352x288`).

### Next debugging steps

1. Enable videobuf2 debug before reproducing (reset to 0 afterwards):

   ```sh
   echo 2 > /sys/module/videobuf2_v4l2/parameters/debug
   echo 2 > /sys/module/videobuf2_common/parameters/debug
   ```

   This prints the exact `vb2` validation/prepare failure reason
   (`invalid buffer type/index/memory`, planes array mismatch, userptr length,
   buffer state, etc.).

2. Inspect the `msm_vidc_3x` queue path:
   - `msm_vidc.c` sets `q->io_modes = VB2_MMAP | VB2_USERPTR`,
     `mem_ops = msm_vidc_vb2_mem_ops` (only dummy get/put_userptr),
     `q->mem_ops` has no attach_dmabuf.
   - `msm_venc_queue_setup()` sets `num_planes` from format/extradata.
   - Check whether OMX-VENC passes `V4L2_MEMORY_USERPTR` or DMABUF, and which
     check in `vb2_queue_or_prepare_buf()` / `__prepare_userptr()` returns
     `-EINVAL`.

3. Test forcing the software AVC encoder (`OMX.google.h264.encoder`) via a
   Stagefright codec-rank property to confirm the rest of the camera -> encoder
   -> MP4 pipeline works. If software encoding works, the remaining issue is
   specifically the Venus/vidc hardware encoder buffer path.

4. Fix video-size reporting: inspect `libcamera_compat_layer.so`'s
   `android_camera_enumerate_supported_video_sizes` ->
   `CameraParameters::getSupportedVideoSizes`; the HAL/parameters currently
   expose only `240x320` and `352x288`. Need to expose 720p/1080p video sizes
   (or fix the parameters) and clear the persisted camera app
   `videoResolutions` setting.

## Phone state at end of checkpoint

- Overlay patches are installed persistently under `/usr/share/halium-overlay/`.
- `camera_service` and `camera provider` were restarted; camera app was closed.
- `videobuf2_*` debug parameters were reset to `0`; background logcat collector stopped.
- SSH helper connects over RNDIS at `10.42.0.1:2222` (password not stored in this repo).
- Last test video artifact on device:
  `/home/phablet/Videos/camera.ubports/video20270101_212851970.mp4` (audio-only).
- Debug log saved on device at `/tmp/cam_live.log` from the last test.
- Host-side reference files: `/tmp/opencode/libaalcamera.so(.patched)`,
  `/tmp/opencode/libmmcamera2_stats_modules.so(.patched)`,
  `/tmp/opencode/libaudioclient.so.orig` / `.patched`.

## Safety / constraints

- Never flash/erase `modem`, `persist`, or bootloader partitions; never relock bootloader.
- Keep OrangeFox recovery and the backup at `~/lavender-backup-2027-01-01`.
- Keep MTP; do not switch to mass storage.
- Bluetooth remains deferred until the end per request.
- RTC/fingerprint are parked; `biometryd.service` stays masked to avoid boot loops.
