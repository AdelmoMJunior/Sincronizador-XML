# -*- coding: utf-8 -*-
"""
Sincronizador XML - Main Entry Point

Sends XML fiscal documents to accounting automatically at the start of each month.
- Single instance enforcement via Windows named mutex
- System tray icon with pystray
- Auto-send scheduler
- Tkinter GUI
"""

import os
import sys
import ctypes
import logging
import logging.handlers
import threading

import pystray
from PIL import Image, ImageDraw


def get_app_dir():
    """Get the directory where the executable/script is located."""
    if getattr(sys, "frozen", False):
        # PyInstaller: use the directory of the actual .exe
        return os.path.dirname(os.path.abspath(sys.executable))
    else:
        return os.path.dirname(os.path.abspath(__file__))


def get_resource_dir():
    """Get the directory for bundled resources (icon, etc.)."""
    if getattr(sys, "frozen", False):
        return sys._MEIPASS
    else:
        return os.path.dirname(os.path.abspath(__file__))


# Setup rotating log (30 days) in logs/ folder next to the exe
APP_DIR = get_app_dir()
LOG_DIR = os.path.join(APP_DIR, "logs")
if not os.path.exists(LOG_DIR):
    try:
        os.makedirs(LOG_DIR)
    except OSError:
        LOG_DIR = APP_DIR  # Fallback to app dir if can't create logs/

log_file = os.path.join(LOG_DIR, "sincronizador.log")
handler = logging.handlers.TimedRotatingFileHandler(
    log_file,
    when="D",
    interval=1,
    backupCount=30,
    encoding="utf-8",
)
handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[handler],
)
logger = logging.getLogger("SincronizadorXML")


# ── Single Instance Lock ──────────────────────────────────────────────────────

MUTEX_NAME = "Global\\SincronizadorXML_SingleInstance"
_mutex_handle = None


def acquire_single_instance():
    """
    Try to acquire a Windows named mutex.
    Returns True if this is the only instance, False otherwise.
    """
    global _mutex_handle
    try:
        kernel32 = ctypes.windll.kernel32
        _mutex_handle = kernel32.CreateMutexW(None, True, MUTEX_NAME)
        last_error = kernel32.GetLastError()
        if last_error == 183:  # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(_mutex_handle)
            _mutex_handle = None
            return False
        return True
    except Exception as e:
        logger.error("Erro ao criar mutex: %s", e)
        return True  # Allow running if mutex fails


def release_single_instance():
    """Release the named mutex."""
    global _mutex_handle
    if _mutex_handle:
        try:
            ctypes.windll.kernel32.ReleaseMutex(_mutex_handle)
            ctypes.windll.kernel32.CloseHandle(_mutex_handle)
        except Exception:
            pass
        _mutex_handle = None


# ── System Tray ───────────────────────────────────────────────────────────────

def create_tray_icon(main_window):
    """Create and run the system tray icon."""

    def get_icon_image():
        """Load or generate tray icon image."""
        res_dir = get_resource_dir()
        icon_path = os.path.join(res_dir, "icon.ico")
        if os.path.exists(icon_path):
            try:
                return Image.open(icon_path)
            except Exception:
                pass

        # Generate a simple icon programmatically
        img = Image.new("RGBA", (64, 64), (26, 82, 118, 255))
        draw = ImageDraw.Draw(img)
        draw.rectangle([16, 8, 48, 56], fill=(255, 255, 255, 230))
        draw.rectangle([16, 8, 48, 18], fill=(137, 180, 250, 255))
        for y in [24, 32, 40, 48]:
            draw.rectangle([22, y, 42, y + 3], fill=(100, 100, 130, 200))
        return img

    def on_show(icon, item):
        """Show main window."""
        main_window.root.after(0, main_window.show)

    def on_config(icon, item):
        """Open config."""
        def _open():
            main_window.show()
            main_window._on_config()
        main_window.root.after(0, _open)

    def on_exit(icon, item):
        """Exit application."""
        icon.stop()
        main_window.root.after(0, _shutdown, main_window)

    menu = pystray.Menu(
        pystray.MenuItem("Sincronizador XML", on_show, default=True),
        pystray.MenuItem(u"Configurações", on_config),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Sair", on_exit),
    )

    icon = pystray.Icon(
        "SincronizadorXML",
        get_icon_image(),
        "Sincronizador XML",
        menu,
    )

    return icon


def _shutdown(main_window):
    """Shutdown the application."""
    logger.info("Encerrando aplicacao...")
    try:
        main_window.root.quit()
        main_window.root.destroy()
    except Exception:
        pass
    release_single_instance()
    os._exit(0)


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    """Application entry point."""
    logger.info("Iniciando Sincronizador XML...")
    logger.info("App dir: %s", APP_DIR)
    logger.info("Log dir: %s", LOG_DIR)

    # Single instance check
    if not acquire_single_instance():
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo(
                "Sincronizador XML",
                "O Sincronizador XML já está em execução.\n"
                "Verifique o ícone na bandeja do sistema."
            )
            root.destroy()
        except Exception:
            pass
        sys.exit(0)

    try:
        import tkinter as tk
        from gui import MainWindow
        from scheduler import SchedulerThread
        import config as cfg_module

        # Create main window
        root = tk.Tk()
        main_window = MainWindow(root)

        # Create system tray icon
        tray_icon = create_tray_icon(main_window)
        main_window.tray_app = tray_icon

        # Start tray in background thread
        tray_thread = threading.Thread(target=tray_icon.run, daemon=True)
        tray_thread.start()

        # Start scheduler
        scheduler = SchedulerThread()
        scheduler.set_status_callback(main_window.update_status)
        scheduler.start()

        # Check if configuration exists
        if not cfg_module.is_configured():
            main_window.show()
            root.after(500, main_window.open_config_if_needed)
        else:
            root.withdraw()

        # Run tkinter mainloop
        root.mainloop()

    except Exception as e:
        logger.error("Erro fatal: %s", e, exc_info=True)
        # Show error to user since exe would just disappear
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror(
                "Erro Fatal - Sincronizador XML",
                "Ocorreu um erro ao iniciar:\n\n{}\n\nVerifique o log em:\n{}".format(
                    str(e), log_file
                )
            )
            r.destroy()
        except Exception:
            pass
    finally:
        release_single_instance()


if __name__ == "__main__":
    main()
