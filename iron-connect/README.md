# Iron Connect Link 0.2.0-beta1

A lightweight local tablet ↔ PC bridge for Xiaomi Pad 5 / Android and Windows 10/11. This clean companion prototype is separate from the previous Iron-Connect-v1.apk; it does not modify the APK or the kernel. The PC hosts the dashboard and temporary shared files; the Android side uses its existing browser, so there is no root, sideload, phone account, cloud relay or always-running Android service.

## Run the portable Windows build

1. Download the **Iron-Connect-Windows-x64** artifact from the latest successful **Iron Connect Windows** GitHub Actions run. GitHub may require sign-in to download workflow artifacts. Extract it; start `Iron-Connect.exe`. The package is an unsigned beta, so confirm its provenance/checksum; don't disable security protections.
2. Keep the console window open. If a Windows firewall prompt appears, allow access **only on Private networks**. The PC dashboard should open automatically.
3. Connect the Windows PC and tablet to the same trusted private Wi-Fi/LAN. Open the tablet URL displayed on the PC, usually `http://192.168.x.x:8765`, in your Android browser. Enter the session pairing code printed on the PC.
4. Upload files in either browser and download them from the other. Paste text into the clipboard panel, Send, then Copy on the receiving device.
5. Download anything you want to keep. Disconnect when finished and stop the PC host with Ctrl+C.

If Windows and the tablet cannot communicate, check the IP (Windows `ipconfig`), private-network firewall permission, and whether your router isolates Wi-Fi clients. No port forwarding is necessary or recommended. For a conflicting port start the executable with `--port 8766`. The tool blocks public peer IPs and requires the expected local Host/Origin.

## What's implemented

- Temporary session pairing code and rate-limited pairing; host-only, HttpOnly, SameSite session cookies.
- Two-way file transfer (256 MiB per file, 1 GiB / 100 files per session), download and removal with a safe filename. Files are downloaded as attachments, not executed.
- Explicit shared text exchange (64 KiB UTF-8); manual clipboard copy and paste.
- Device list with recent activity and local host pairing details; desktop and tablet responsive dashboard.
- Session-local storage, no account, no auto startup, no remote shell, no telemetry.
- Optional HTTPS using a user-provided certificate already trusted by both browsers: `Iron-Connect.exe --cert certificate.pem --key key.pem`. Certificate must cover the host IPs. Use a LAN certificate setup you control; the app does not install trust certificates.

## Important limitations

- Default HTTP is **not encrypted**. Pairing protects against casual unauthorized requests, not passive sniffing or attacks by someone on the same network. Use only on a trusted private LAN, do not send sensitive files or passwords, do not share the pairing code, and never expose or port-forward the host. HTTPS is optional and only safe with valid certificate verification.
- The PC stores uploads in a temporary directory. They normally disappear on graceful exit; a crash or forced shutdown may leave temporary files. Don't treat this as a backup.
- No automatic clipboard sync, background tablet service, discovery, screen mirroring, input sharing, second display, notifications, battery sync or remote shutdown yet. No Windows or Android hardware claim until real-device testing.
- Windows x64 is the target. Windows ARM and 32-bit hosts are not covered by this build.
- The earlier APK is not required for this companion and has not been updated.

## Source / tests

Requires Python 3.12 on a development machine (not needed by the portable executable):

```text
python iron_connect.py
python -m unittest -v
```

The local tests cover two independently paired clients, byte-exact file transfer, text transfer, deletion, logout, unauthenticated access, invalid pairing, pairing rate limit, cross-site and wrong-host rejection, path sanitization, session storage limits and response headers. The dashboard JavaScript passed a syntax check. A browser interaction test could not run in the cloud workspace because there was no installed Chromium engine.

Follow-up development: optional authenticated native Android client with certificate pinning, discovery, notification relay, explicit scrcpy integration, and PC controls with opt-in permissions. Keep this beta independent of Iron kernel/ROM development branches.
