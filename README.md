# Ubuntu Touch 24.04 (Halium 13) on Xiaomi Redmi Note 7 (lavender)

Checkpoint: **2027-01-01**

Static status page: [`lavender-status.html`](lavender-status.html)

## Stack

- UBports Ubuntu Touch 24.04 (Noble), Halium 13 / Android 13 (API 33)
- LineageOS 20 vendor images
- Custom kernel `4.19.325-cip138-st22-wintermelon` (`#13`), branch `halium-13-lavender`
- Kernel fork: <https://github.com/kudanilmakantahwu/android_kernel_xiaomi_sdm660_southwest-ng/tree/halium-13-lavender>
- Flashed boot image sha256: `b91b898e7100f0a675f34fba43aadd90615bb4c952e24c831faf375abd722eff`

## Status at checkpoint

**22 Working · 5 Partial · 6 Not working · 18 Untested** (tested-feature score 74%)

- **Working:** UI/GPU, touchscreen, Wi-Fi, LTE data, calls/SMS stack present, audio playback + microphone, earphone routing/audio routing, sensors/rotation, camera photo + camera switching, torchlight (udev/DeviceInfo fix; reboot re-test pending), MTP (kept), charging online/offline, recovery/backup path, volume buttons, shutdown/reboot.
- **Partial:** camera video (recording starts and captures audio, but the video track fails), notification LED, battery percentage/energy reporting, hotspot, GPS.
- **Not working / blocked:** Bluetooth (deferred by request), fingerprint reader + RTC (Keymaster `-24` with RTC at 1970; `biometryd` masked), auto-brightness, ADB.
- **Untested:** calls/SMS/MMS/VoLTE in practice, vibration, proximity, hotspot clients, hardware video playback, Waydroid, SD card, reset to defaults.

## Default password / first-run Wizard

The flashable rootfs default has an **empty** `phablet` password and no
`wizard-has-run` marker. On a clean first boot, the Lomiri first-run Wizard
shows its Lock Screen page (`70-passwd-type.qml`) so the user can choose and set
their own passcode/password. The current development device keeps its existing
system-data password for SSH/sudo access until a clean flash/reset.

## Camera video: current blocker

Recording no longer hangs after three rootfs/overlay patches (see [`patches/`](patches/README.md)):

1. `libaalcamera.so`: audio sampling rate `96000 -> 48000`.
2. `libmmcamera2_stats_modules.so`: bypass `dmbr_aec_calculate` null deref crash.
3. `libaudioclient.so`: skip `releaseAudioSessionId` to avoid the AudioSystem lock deadlock caused by the missing `media.audio_flinger` service.

What remains:

- The OMX hardware video encoder rejects the first frame:
  `OMX-VENC: Failed to qbuf (etb) to driver` -> `msm_vidc: err: Failed to qbuf, -22` -> `ACodec ERROR(0x80001009)` -> `MPEG4Writer: Video track stopped. Status:-1007`.
- Stopping shows the camera app popup **“Capture Failed”**; the MP4 contains audio only.
- Video resolution is limited to `240x320` / `352x288` because the camera HAL only reports those video sizes; the app selects `352x288`.

Details and next debugging steps are in [`docs/CHECKPOINT-2027-01-01.md`](docs/CHECKPOINT-2027-01-01.md).

## Repository contents

- [`lavender-status.html`](lavender-status.html) — self-contained static status page (English, light/dark, filters/search).
- [`docs/CHECKPOINT-2027-01-01.md`](docs/CHECKPOINT-2027-01-01.md) — full checkpoint state, patches, evidence and next steps.
- [`patches/`](patches/README.md) — reproducible binary patch scripts, hashes and device config files.
- [`scripts/`](scripts/README.md) — sanitized helper examples (no device password stored), including `rootfs-empty-password.sh`.

## Safety notes

- Never flash/erase `modem`, `persist`, or bootloader partitions; never relock the bootloader.
- Keep the OrangeFox recovery / backup restore path intact (`~/lavender-backup-2027-01-01` on the build host).
- MTP is kept; do not switch to mass storage.
- Bluetooth remains deferred until the end.
