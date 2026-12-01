# Environmental Monitor Desktop App

Starter desktop application for the IoT-Based Environmental Monitoring System.

## Included

- Dashboard
- Live computer clock/date
- Indoor temperature card
- Indoor humidity card
- Outdoor temperature card
- Outdoor humidity card
- Min / average / max summary
- Temperature trend chart
- Historical data table
- Device Setup page
- Firmware page placeholder
- Sample sensor data

## First-time setup on Windows

### Easiest method

1. Double-click `setup_windows.bat`.
2. Wait until setup completes.
3. Double-click `run_app.bat`.

### VS Code method

1. Open `EnvironmentalMonitorApp.code-workspace` in VS Code.
2. Open Terminal.
3. Run:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## What to modify later

### Google Sheets
Replace the local CSV loading in `main.py` with your Google Sheet source.

### Site name
Search for `Ramro Mato • Monitoring Site 01` in `main.py` and change it.

### Device Setup
The visual form is ready. Actual ESP32 communication will be added later when hardware is available.

### Firmware
The visual firmware page is ready. USB detection and ESP32 flashing will be added later.

## Build EXE later

```powershell
pyinstaller --onefile --windowed --name EnvironmentalMonitor main.py
```

The EXE will appear in `dist/`.
