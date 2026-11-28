# ORBIT 53

**Wireless Mobile Control Center**

ORBIT 53 is a Windows desktop application designed to provide a unified interface for network discovery and authorized Android device connectivity.

## Project Owner

**Hafiz Subhan Ali**
Instagram: [@ch_subhan53](https://www.instagram.com/ch_subhan53/)
GitHub: [chsubhan53](https://github.com/chsubhan53)

## Features

- Wi-Fi network discovery
- Android device identification
- Authorized ADB pairing
- Multi-device dashboard
- Screen mirroring through scrcpy
- Laptop Audio / Mobile Audio selection
- Network scan reports

Android connection and screen mirroring use the required ADB and scrcpy tools. The automatic Windows installer installs and verifies these tools.

## Requirements

- Windows 10 or later
- Python 3.12
- PySide6
- Android Platform Tools (ADB), required
- scrcpy, required

## Installation

1. Download or clone this repository.
2. Open PowerShell in the ORBIT 53 folder.
3. Install Python dependencies:

```powershell
py -3.12 -m pip install -r requirements.txt
```

4. Start the desktop dashboard:

```powershell
py -3.12 .\ORBIT53_Dashboard.py
```

You can also double-click `START-ORBIT53.bat`.

## Network Scanner

The PowerShell network scanner can be started separately:

```powershell
powershell -ExecutionPolicy Bypass -File .\ORBIT53.ps1
```

If Windows blocks script execution, the command above runs the script with a temporary execution-policy override for that process.

## Android Connection

1. Enable Developer Options on your own Android device.
2. Enable USB debugging or Wireless debugging.
3. Connect or pair the device using its displayed pairing instructions.
4. Run INSTALL-ORBIT53.bat to install the required ADB and scrcpy tools.
5. Only connect to devices you own or are authorized to manage.

## Dependencies

Install Python dependencies using:

```powershell
py -3.12 -m pip install -r requirements.txt
```

ADB and scrcpy are required external tools. The automatic Windows installer installs them through the official WinGet scrcpy package.

## Project Structure

```text
ORBIT 53/
├── assets/
├── backups/
├── config/
├── data/
├── logs/
├── modules/
│   └── NetworkScanner.ps1
├── ORBIT53.ps1
├── ORBIT53_Dashboard.py
├── START-ORBIT53.bat
├── requirements.txt
├── README.md
└── LICENSE
```

Generated scan reports, logs, and backups are local project data and should not be uploaded.

## License

This project is licensed under the MIT License. See `LICENSE` for details.

## Configuration

A sample configuration is provided at `config/settings.example.json`.

To create your local configuration, copy it:

```powershell
Copy-Item .\config\settings.example.json .\config\settings.json
```

Your local `config/settings.json` is excluded from Git tracking.

## Automatic Windows Installation

1. Download the repository ZIP from GitHub and extract it.
2. Open the extracted `ORBIT 53` folder.
3. Double-click `INSTALL-ORBIT53.bat`.
4. The setup checks for Python 3.12. If missing, it attempts installation through Windows Package Manager (winget).
5. It installs Python dependencies, checks the dashboard, and creates an `ORBIT 53` Desktop shortcut.

Internet access is required for downloading Python and Python packages. Windows may ask for permission during installation.

If automatic Python installation is unavailable, install Python 3.12 manually and run the installer again.

ADB and scrcpy are required tools for Android connection and screen mirroring. The automatic Windows setup installs and verifies both tools.
