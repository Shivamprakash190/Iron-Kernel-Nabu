# Iron Connect 0.3 Beta 1 — Independent Android Workspace

This branch keeps the 0.2 web beta unchanged. Install the Windows x64 portable bundle and the Android APK from the GitHub Actions artifacts for this branch. The APK targets Android 13 (min Android 8); the independent display needs a compatible ROM and authorized ADB, and was designed for Nabu ArrowOS Android 13.

## Run on Windows and tablet

1. Extract the Windows ZIP to a folder. Keep the included scrcpy folder alongside the executable.
2. Install the Android APK on the tablet. Android may ask permission to install apps from that source. This is a debug-signed test APK with a separate package name; if an earlier build has a different certificate, keep your data and uninstall only the conflicting Iron Connect APK after checking what will be lost. Never disable device security protections.
3. Run Iron-Connect.exe on Windows. If prompted, allow network access only on private networks. The PC dashboard opens on loopback; the Android APK uses a different encrypted HTTPS port.
4. In the Android app, enter the PC's private IPv4 address/port, pairing code and the first 32 or all 64 hex characters of the certificate fingerprint shown by the PC. Verify that fingerprint directly against your PC. The temporary certificate changes on every PC restart.
5. Upload and download files, manually share clipboard text, and see the tablet battery. Downloads are saved through Android's standard file picker.

## Independent Android apps on PC

The feature uses the upstream open-source Genymobile scrcpy v3.3.4 virtual-display feature, bundled unmodified with its dependencies/licenses. The source and signed release link are at https://github.com/Genymobile/scrcpy/releases/tag/v3.3.4. It is not an Android emulator and does not clone apps or copy their data.

- USB: On the Pad 5, enable Developer options and USB debugging. Connect USB, and approve this PC on the tablet. In the PC dashboard press Find USB / Wi-Fi devices.
- Wi-Fi: In Developer options enable Wireless debugging, tap Pair device with pairing code, and enter the displayed pairing IP:port and six-digit code in the local PC dashboard. Then use the **different connection IP:port** shown on the main Wireless debugging screen to connect. The regular Iron Connect pairing code is separate. Disable wireless debugging when finished; never port-forward ADB or allow an unknown computer.
- Select the authorized device, then Load Android apps and select a package. For a full app menu select Iron Workspace (com.iron.connect). Launch independently. The APK opens an app drawer when started on a non-default display.
- Choose 720p (lower resource use), 900p or 1080p, and full screen. The default is 30 FPS, 6 Mbps, and no audio forwarding, so tablet sound is not redirected. Closing the window destroys that virtual display rather than explicitly moving its apps to the tablet screen.
- Mirror tablet screen is a separate mode; it is not the same as independent mode.
- Optional duplicate audio on Android 13+ can forward permitted device playback while keeping it on the tablet; it is not isolated per app and may include YouTube sound. No promise of two independent audio endpoints, calls, PC microphone or webcam redirection. Use official linked WhatsApp/Telegram Windows clients for reliable PC calls.
- Android apps may not support secondary displays, may move an already-running task between displays, may block screen capture or require the device microphone/camera. DRM, protected screens, security checks and app restrictions are not bypassed. ROM multi-resume policies can affect simultaneous playback. Hardware testing on Nabu is still necessary.

## Large files

32 GiB per file, 64 GiB maximum session quota, 100 files; additionally limited by free disk space (512 MiB reserve). Streaming uses 256 KiB chunks and SHA-256 receipts; uploads/downloads in the native client verify digest. The browser downloads without buffering files into JavaScript memory. A PC session normally deletes its temporary files on graceful exit, so download files you need to retain. A forced stop may leave temp files. The Android APK uses SAF and needs a known file size from the provider; save files locally first if the provider does not report size. Keep the APK visible during large transfers. There is progress/cancel, but no interrupted-transfer resume yet. A partially saved Android file after cancellation/error should be discarded by the user.

Use `Iron-Connect.exe --storage-dir D:\\Transfers` (directory must already exist; choose a drive with sufficient free space) to change the temporary session drive. On Windows, NTFS/exFAT handles files over 4 GiB, while FAT32 cannot.

## Security and limitations

PC-only dashboard binds 127.0.0.1, Android uses TLS 1.2+ with a manually verified SHA-256 certificate pin and a session pairing code. ADB actions require a local authenticated PC session, not a LAN/Android session. APK clients cannot invoke ADB commands. No remote shell endpoint or root. Pairing state and files are session-only, no cloud relay, no auto-start. Android signing key is generated for the CI beta and not published; future builds may need an uninstall/reinstall until release signing is provisioned.

Pending from the broader Iron Connect roadmap: notification relay, automatic clipboard/file sync, automatic discovery, PC remote touchpad/shutdown, real second Windows monitor, pen pressure, PC-to-Android microphone/camera and independent per-app audio. No claim of hardware verification.

## Build

Python 3.12 + cryptography; GitHub Actions builds Windows with PyInstaller and compiles Android with the official SDK tooling. `python -m unittest -v` covers sessions, byte-exact large-file streaming, TLS, ADB command validation and rejection of an APK request to the local-only desktop endpoint.
