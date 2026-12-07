# AveScreen
Lightweight screenshot tool. Version 1.0
```
 █████╗ ██╗   ██╗███████╗███████╗ ██████╗██████╗ ███████╗███████╗███╗   ██╗
██╔══██╗██║   ██║██╔════╝██╔════╝██╔════╝██╔══██╗██╔════╝██╔════╝████╗  ██║
███████║██║   ██║█████╗  ███████╗██║     ██████╔╝█████╗  █████╗  ██╔██╗ ██║
██╔══██║╚██╗ ██╔╝██╔══╝  ╚════██║██║     ██╔══██╗██╔══╝  ██╔══╝  ██║╚██╗██║
██║  ██║ ╚████╔╝ ███████╗███████║╚██████╗██║  ██║███████╗███████╗██║ ╚████║
╚═╝  ╚═╝  ╚═══╝  ╚══════╝╚══════╝ ╚═════╝╚═╝  ╚═╝╚══════╝╚══════╝╚═╝  ╚═══╝
```
## Install (Windows)
Download the latest `AveScreen.exe` from [Releases](https://github.com/xl15kot/AveScreen/releases) and run it.
## Install (Linux, manual build)
```bash
git clone https://github.com/xl15kot/AveScreen.git
cd AveScreen
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```
To build a standalone binary on Linux:
```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name AveScreen --icon icon.ico main.py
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

## Hotkeys
| Action | Default |
|--------|---------|
| Start screenshot | `Ctrl+Shift+A` |

## Dependencies
- `PyQt5`
- `pynput`

## Screenshots
| Dark (RU) | Light (RU) |
|---|---|
| ![Main dark RU](screenshots/main_dark_ru.png) | ![Main light RU](screenshots/main_light_ru.png) |

| Dark (EN) | Light (EN) |
|---|---|
| ![Main dark EN](screenshots/main_dark_en.png) | ![Main light EN](screenshots/main_light_en.png) |

| Capture overlay |
|---|
| ![Capture overlay](screenshots/overlay_capture.png) |

---

## AveScreen
Лёгкий инструмент для скриншотов. Версия 1.0

## Установка (Windows)
Скачайте последнюю версию `AveScreen.exe` из [Releases](https://github.com/xl15kot/AveScreen/releases) и запустите.

## Установка (Linux, ручная сборка)
```bash
git clone https://github.com/xl15kot/AveScreen.git
cd AveScreen
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```
Сборка standalone-бинарника на Linux:
```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name AveScreen --icon icon.ico main.py
```

## Возможности
- Выделение области экрана
- Инструменты аннотаций: карандаш, стрелка, прямоугольник, маркер, размытие, текст
- Копирование в буфер обмена / сохранение в файл
- Глобальная горячая клавиша для быстрого захвата
- Работа в системном трее
- Тема: светлая / тёмная / системная
- Интерфейс: русский / английский
- Настраиваемая папка сохранения, уведомления, запуск в трее

## Горячие клавиши
| Действие | По умолчанию |
|----------|--------------|
| Сделать скриншот | `Ctrl+Shift+A` |

## Зависимости
- `PyQt5`
- `pynput`
