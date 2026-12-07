# AveScreen
Lightweight screenshot tool. Version 1.0
```
    _             ____                           
   / \__   _____ / ___|  ___ _ __ ___  ___ _ __  
  / _ \ \ / / _ \\___ \ / __| '__/ _ \/ _ \ '_ \ 
 / ___ \ V /  __/ ___) | (__| | |  __/  __/ | | |
/_/   \_\_/ \___||____/ \___|_|  \___|\___|_| |_|
```

## Features
- Area screenshot selection
- Annotation tools: pen, arrow, rectangle, marker, blur, text
- Copy to clipboard / save to file
- Global hotkey for quick capture
- System tray mode
- Light / Dark / System theme
- Russian / English interface
- Configurable save folder, notifications, autostart in tray

## Install (Windows)
Download the latest `AveScreen.exe` from [Releases](https://github.com/xl15kot/AveScreen/releases) and run it.

## Install (Linux, manual build)
Linux version needs to be built manually on your PC:

```bash
git clone https://github.com/xl15kot/AveScreen.git
cd AveScreen
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

To build a standalone binary on Linux (optional):
```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name AveScreen main.py
```

## Hotkeys
- `Ctrl+Shift+A` — start screenshot (default, can be changed in settings)

## Dependencies
- `PyQt5`
- `pynput` (for global hotkeys)

## Screenshot
> Add screenshots here.
