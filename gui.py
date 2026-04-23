# -*- coding: utf-8 -*-
"""
GUI module for Sincronizador XML.
Tkinter-based interface with main window, configuration screen, and manual send dialog.
"""

import os
import sys
import threading
import logging
from datetime import datetime
try:
    import tkinter as tk
    from tkinter import ttk, messagebox, filedialog
except ImportError:
    import Tkinter as tk
    import ttk
    import tkMessageBox as messagebox
    import tkFileDialog as filedialog

import config
from scheduler import send_for_period, get_previous_month

logger = logging.getLogger("SincronizadorXML")

# Colors
BG_COLOR = "#1e1e2e"
BG_SECONDARY = "#2a2a3e"
BG_CARD = "#313145"
FG_COLOR = "#cdd6f4"
FG_SECONDARY = "#a6adc8"
ACCENT = "#89b4fa"
ACCENT_HOVER = "#74c7ec"
GREEN = "#a6e3a1"
RED = "#f38ba8"
BORDER_COLOR = "#45475a"
ENTRY_BG = "#383850"
BTN_BG = "#45475a"


def center_window(win, width=None, height=None):
    """Center a window on the screen."""
    win.update_idletasks()
    w = width or win.winfo_width()
    h = height or win.winfo_height()
    sw = win.winfo_screenwidth()
    sh = win.winfo_screenheight()
    x = (sw - w) // 2
    y = (sh - h) // 2
    win.geometry("{}x{}+{}+{}".format(w, h, x, y))


def _apply_theme(root):
    """Apply dark theme to ttk widgets."""
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure(".", background=BG_COLOR, foreground=FG_COLOR,
                     fieldbackground=ENTRY_BG, bordercolor=BORDER_COLOR,
                     insertcolor=FG_COLOR)
    style.configure("TFrame", background=BG_COLOR)
    style.configure("Card.TFrame", background=BG_CARD)
    style.configure("TLabel", background=BG_COLOR, foreground=FG_COLOR,
                     font=("Segoe UI", 10))
    style.configure("Header.TLabel", background=BG_COLOR, foreground=ACCENT,
                     font=("Segoe UI", 18, "bold"))
    style.configure("SubHeader.TLabel", background=BG_COLOR, foreground=FG_COLOR,
                     font=("Segoe UI", 12, "bold"))
    style.configure("Card.TLabel", background=BG_CARD, foreground=FG_COLOR,
                     font=("Segoe UI", 10))
    style.configure("CardHeader.TLabel", background=BG_CARD, foreground=ACCENT,
                     font=("Segoe UI", 11, "bold"))
    style.configure("Status.TLabel", background=BG_COLOR, foreground=FG_SECONDARY,
                     font=("Segoe UI", 9))
    style.configure("Success.TLabel", background=BG_COLOR, foreground=GREEN,
                     font=("Segoe UI", 10))
    style.configure("Error.TLabel", background=BG_COLOR, foreground=RED,
                     font=("Segoe UI", 10))

    style.configure("TButton", background=ACCENT, foreground="#1e1e2e",
                     font=("Segoe UI", 10, "bold"), padding=(16, 8),
                     borderwidth=0)
    style.map("TButton",
              background=[("active", ACCENT_HOVER), ("disabled", BORDER_COLOR)],
              foreground=[("disabled", FG_SECONDARY)])

    style.configure("Secondary.TButton", background=BTN_BG, foreground=FG_COLOR,
                     font=("Segoe UI", 10), padding=(16, 8))
    style.map("Secondary.TButton",
              background=[("active", BORDER_COLOR)])

    style.configure("Danger.TButton", background=RED, foreground="#1e1e2e",
                     font=("Segoe UI", 10), padding=(8, 4))
    style.map("Danger.TButton",
              background=[("active", "#eba0ac")])

    style.configure("TEntry", fieldbackground=ENTRY_BG, foreground=FG_COLOR,
                     insertcolor=FG_COLOR, padding=6,
                     font=("Segoe UI", 10))

    style.configure("TCheckbutton", background=BG_CARD, foreground=FG_COLOR,
                     font=("Segoe UI", 10))
    style.map("TCheckbutton", background=[("active", BG_CARD)])

    style.configure("TCombobox", fieldbackground=ENTRY_BG, foreground=FG_COLOR,
                     padding=6, font=("Segoe UI", 10))
    style.map("TCombobox", fieldbackground=[("readonly", ENTRY_BG)],
              foreground=[("readonly", FG_COLOR)])

    style.configure("Horizontal.TProgressbar", background=ACCENT,
                     troughcolor=BG_SECONDARY)

    style.configure("TLabelframe", background=BG_COLOR, foreground=ACCENT,
                     font=("Segoe UI", 10, "bold"))
    style.configure("TLabelframe.Label", background=BG_COLOR, foreground=ACCENT,
                     font=("Segoe UI", 10, "bold"))

    # Listbox styling is handled directly since ttk doesn't have TListbox
    root.option_add("*Listbox.background", ENTRY_BG)
    root.option_add("*Listbox.foreground", FG_COLOR)
    root.option_add("*Listbox.selectBackground", ACCENT)
    root.option_add("*Listbox.selectForeground", "#1e1e2e")
    root.option_add("*Listbox.font", ("Segoe UI", 10))


class MainWindow:
    """Main application window."""

    def __init__(self, root, tray_app=None):
        self.root = root
        self.tray_app = tray_app
        self.root.title("Sincronizador XML")
        self.root.geometry("520x420")
        self.root.resizable(False, False)
        self.root.configure(bg=BG_COLOR)
        center_window(self.root, 520, 420)

        # Try to set icon
        icon_path = self._get_icon_path()
        if icon_path and os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except tk.TclError:
                pass

        _apply_theme(self.root)

        # Intercept close to minimize to tray
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()

    def _get_icon_path(self):
        """Get the icon file path."""
        if getattr(sys, "frozen", False):
            base = sys._MEIPASS
        else:
            base = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(base, "icon.ico")

    def _build_ui(self):
        """Build the main window UI."""
        main_frame = ttk.Frame(self.root, padding=25)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Title
        ttk.Label(main_frame, text=u"\u2601 Sincronizador XML",
                  style="Header.TLabel").pack(anchor=tk.W)
        ttk.Label(main_frame, text="Envio automático de XMLs para contabilidade",
                  style="Status.TLabel").pack(anchor=tk.W, pady=(0, 20))

        # Status card
        status_frame = ttk.Frame(main_frame, style="Card.TFrame", padding=15)
        status_frame.pack(fill=tk.X, pady=(0, 20))

        ttk.Label(status_frame, text="Status",
                  style="CardHeader.TLabel").pack(anchor=tk.W)

        self.status_label = ttk.Label(status_frame, text="Aguardando...",
                                       style="Card.TLabel", wraplength=430)
        self.status_label.pack(anchor=tk.W, pady=(5, 0))

        # Last send info
        cfg = config.load()
        last_info = self._get_last_send_info(cfg)
        self.last_sent_label = ttk.Label(status_frame, text=last_info,
                                          style="Card.TLabel")
        self.last_sent_label.pack(anchor=tk.W, pady=(5, 0))

        # Progress bar (hidden by default)
        self.progress = ttk.Progressbar(main_frame, mode="indeterminate",
                                         style="Horizontal.TProgressbar")

        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        self.btn_send = ttk.Button(btn_frame, text=u"\u2709  Enviar Agora",
                                    command=self._on_send_now)
        self.btn_send.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_config = ttk.Button(btn_frame, text=u"\u2699  Configurações",
                                      command=self._on_config,
                                      style="Secondary.TButton")
        self.btn_config.pack(side=tk.LEFT)

        # Config status at bottom
        config_ok = config.is_configured(cfg)
        config_text = (u"\u2713 Configurado" if config_ok
                       else u"\u2717 Não configurado - clique em Configurações")
        config_style = "Success.TLabel" if config_ok else "Error.TLabel"
        self.config_status = ttk.Label(main_frame, text=config_text,
                                        style=config_style)
        self.config_status.pack(anchor=tk.W, pady=(20, 0))

    def _get_last_send_info(self, cfg):
        """Build last-sent info text."""
        last_sent = cfg.get("last_sent", {})
        if not last_sent:
            return "Nenhum envio realizado ainda."
        parts = []
        for path, period in last_sent.items():
            folder = os.path.basename(path)
            if len(period) == 6:
                display = "{}/{}".format(period[4:6], period[0:4])
            else:
                display = period
            parts.append(u"{}: último envio {}".format(folder, display))
        return " | ".join(parts)

    def _on_close(self):
        """Minimize to tray on close."""
        self.root.withdraw()

    def _on_config(self):
        """Open configuration window."""
        ConfigWindow(self.root, on_save=self._refresh_status)

    def _on_send_now(self):
        """Open manual send dialog."""
        cfg = config.load()
        if not config.is_configured(cfg):
            messagebox.showwarning(
                "Configuração Necessária",
                "Configure a aplicação antes de enviar.\n"
                "Clique em Configurações para começar."
            )
            return
        ManualSendDialog(self.root, cfg, on_status=self.update_status,
                         on_complete=self._refresh_status)

    def _refresh_status(self):
        """Refresh status labels."""
        cfg = config.load()
        self.last_sent_label.config(text=self._get_last_send_info(cfg))
        config_ok = config.is_configured(cfg)
        if config_ok:
            self.config_status.config(text=u"\u2713 Configurado",
                                       style="Success.TLabel")
        else:
            self.config_status.config(
                text=u"\u2717 Não configurado - clique em Configurações",
                style="Error.TLabel")

    def update_status(self, text):
        """Update status label (thread-safe)."""
        try:
            self.root.after(0, lambda: self.status_label.config(text=text))
        except Exception:
            pass

    def show(self):
        """Show the main window."""
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def open_config_if_needed(self):
        """Open config window if not configured."""
        cfg = config.load()
        if not config.is_configured(cfg):
            self.show()
            ConfigWindow(self.root, on_save=self._refresh_status)


class ConfigWindow(tk.Toplevel):
    """Configuration window."""

    def __init__(self, parent, on_save=None):
        super(ConfigWindow, self).__init__(parent)
        self.on_save = on_save
        self.title(u"Configurações - Sincronizador XML")
        self.geometry("580x650")
        self.resizable(False, False)
        self.configure(bg=BG_COLOR)
        center_window(self, 580, 650)
        self.transient(parent)
        self.grab_set()

        _apply_theme(self)

        # Load current config
        self.cfg = config.load()

        self._build_ui()
        self.focus_force()

    def _build_ui(self):
        """Build configuration UI."""
        # Scrollable frame
        canvas = tk.Canvas(self, bg=BG_COLOR, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        scroll_frame = ttk.Frame(canvas, padding=20)

        scroll_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=scroll_frame, anchor="nw",
                             width=560)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind mousewheel
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # Title
        ttk.Label(scroll_frame, text=u"\u2699 Configurações",
                  style="Header.TLabel").pack(anchor=tk.W, pady=(0, 15))

        # === XML Paths ===
        lf_amsoft = ttk.LabelFrame(scroll_frame, text=" Diretórios XML ",
                                    padding=10)
        lf_amsoft.pack(fill=tk.X, pady=(0, 15))

        self.paths_listbox = tk.Listbox(lf_amsoft, height=4)
        self.paths_listbox.pack(fill=tk.X, pady=(0, 5))

        for p in self.cfg.get("amsoft_paths", []):
            self.paths_listbox.insert(tk.END, p)

        paths_btn_frame = ttk.Frame(lf_amsoft)
        paths_btn_frame.pack(fill=tk.X)

        ttk.Button(paths_btn_frame, text=u"+ Adicionar",
                    command=self._add_path,
                    style="Secondary.TButton").pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(paths_btn_frame, text=u"- Remover",
                    command=self._remove_path,
                    style="Danger.TButton").pack(side=tk.LEFT)

        # === Accountant Email ===
        lf_email = ttk.LabelFrame(scroll_frame, text=" E-mail do Contador ",
                                   padding=10)
        lf_email.pack(fill=tk.X, pady=(0, 15))

        ttk.Label(lf_email, text="E-mail:").pack(anchor=tk.W)
        self.email_var = tk.StringVar(value=self.cfg.get("accountant_email", ""))
        ttk.Entry(lf_email, textvariable=self.email_var, width=50).pack(
            fill=tk.X, pady=(2, 0))

        # === SMTP Settings ===
        lf_smtp = ttk.LabelFrame(scroll_frame, text=" Configurações de E-mail (SMTP) ",
                                  padding=10)
        lf_smtp.pack(fill=tk.X, pady=(0, 15))

        smtp = self.cfg.get("smtp", {})

        # Server
        ttk.Label(lf_smtp, text="Servidor SMTP:").pack(anchor=tk.W)
        self.smtp_server = tk.StringVar(value=smtp.get("server", ""))
        ttk.Entry(lf_smtp, textvariable=self.smtp_server, width=50).pack(
            fill=tk.X, pady=(2, 8))

        # Port + TLS in same row
        port_frame = ttk.Frame(lf_smtp)
        port_frame.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(port_frame, text="Porta:").pack(side=tk.LEFT)
        self.smtp_port = tk.StringVar(value=str(smtp.get("port", 587)))
        ttk.Entry(port_frame, textvariable=self.smtp_port, width=8).pack(
            side=tk.LEFT, padx=(5, 20))

        self.smtp_tls = tk.BooleanVar(value=smtp.get("tls", True))
        ttk.Checkbutton(port_frame, text="Usar TLS",
                         variable=self.smtp_tls).pack(side=tk.LEFT)

        # Username
        ttk.Label(lf_smtp, text="Usuário (e-mail):").pack(anchor=tk.W)
        self.smtp_user = tk.StringVar(value=smtp.get("username", ""))
        ttk.Entry(lf_smtp, textvariable=self.smtp_user, width=50).pack(
            fill=tk.X, pady=(2, 8))

        # Password
        ttk.Label(lf_smtp, text="Senha / App Password:").pack(anchor=tk.W)
        self.smtp_pass = tk.StringVar(value=smtp.get("password", ""))
        ttk.Entry(lf_smtp, textvariable=self.smtp_pass, width=50,
                   show="*").pack(fill=tk.X, pady=(2, 0))

        # === Save / Cancel ===
        btn_frame = ttk.Frame(scroll_frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Button(btn_frame, text=u"\u2713  Salvar",
                    command=self._save).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="Cancelar",
                    command=self.destroy,
                    style="Secondary.TButton").pack(side=tk.LEFT)

    def _add_path(self):
        """Add an XML directory."""
        path = filedialog.askdirectory(title="Selecione a pasta XML")
        if path:
            path = os.path.normpath(path)

            # Check for duplicates
            current = list(self.paths_listbox.get(0, tk.END))
            if path not in current:
                self.paths_listbox.insert(tk.END, path)

    def _remove_path(self):
        """Remove selected XML directory."""
        selection = self.paths_listbox.curselection()
        if selection:
            self.paths_listbox.delete(selection[0])

    def _save(self):
        """Save configuration."""
        # Validate
        email = self.email_var.get().strip()
        server = self.smtp_server.get().strip()
        user = self.smtp_user.get().strip()
        password = self.smtp_pass.get().strip()
        paths = list(self.paths_listbox.get(0, tk.END))

        try:
            port = int(self.smtp_port.get().strip())
        except ValueError:
            messagebox.showerror("Erro", "Porta SMTP inválida.")
            return

        if not paths:
            messagebox.showwarning("Aviso", "Adicione pelo menos um diretório XML.")
            return
        if not email:
            messagebox.showwarning("Aviso", "Informe o e-mail do contador.")
            return
        if not server:
            messagebox.showwarning("Aviso", "Informe o servidor SMTP.")
            return
        if not user:
            messagebox.showwarning("Aviso", "Informe o usuário SMTP.")
            return
        if not password:
            messagebox.showwarning("Aviso", "Informe a senha SMTP.")
            return

        # Save
        self.cfg["amsoft_paths"] = paths
        self.cfg["accountant_email"] = email
        self.cfg["smtp"] = {
            "server": server,
            "port": port,
            "tls": self.smtp_tls.get(),
            "username": user,
            "password": password,
        }

        config.save(self.cfg)
        messagebox.showinfo("Sucesso", "Configurações salvas com sucesso!")

        if self.on_save:
            self.on_save()
        self.destroy()


class ManualSendDialog(tk.Toplevel):
    """Manual send dialog with month/year selector."""

    def __init__(self, parent, cfg, on_status=None, on_complete=None):
        super(ManualSendDialog, self).__init__(parent)
        self.cfg = cfg
        self.on_status = on_status
        self.on_complete = on_complete
        self.send_thread = None
        self.stop_event = threading.Event()

        self.title("Enviar Agora")
        self.geometry("400x280")
        self.resizable(False, False)
        self.configure(bg=BG_COLOR)
        center_window(self, 400, 280)
        self.transient(parent)
        self.grab_set()

        _apply_theme(self)
        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.focus_force()

    def _build_ui(self):
        """Build the send dialog."""
        main_frame = ttk.Frame(self, padding=25)
        main_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main_frame, text=u"\u2709 Enviar XMLs",
                  style="Header.TLabel").pack(anchor=tk.W, pady=(0, 15))

        ttk.Label(main_frame, text="Selecione o período para envio:").pack(
            anchor=tk.W, pady=(0, 10))

        # Month/Year selectors
        period_frame = ttk.Frame(main_frame)
        period_frame.pack(fill=tk.X, pady=(0, 15))

        # Default to previous month
        _, prev_month, _ = get_previous_month()
        now = datetime.now()
        prev_year = now.year
        if now.month == 1:
            prev_year = now.year - 1

        ttk.Label(period_frame, text="Mês:").pack(side=tk.LEFT)
        months = ["{:02d}".format(m) for m in range(1, 13)]
        self.month_var = tk.StringVar(value="{:02d}".format(prev_month))
        month_cb = ttk.Combobox(period_frame, textvariable=self.month_var,
                                 values=months, width=5, state="readonly")
        month_cb.pack(side=tk.LEFT, padx=(5, 20))

        ttk.Label(period_frame, text="Ano:").pack(side=tk.LEFT)
        years = [str(y) for y in range(2000, 2101)]
        self.year_var = tk.StringVar(value=str(prev_year))
        year_cb = ttk.Combobox(period_frame, textvariable=self.year_var,
                                values=years, width=8, state="readonly")
        year_cb.pack(side=tk.LEFT, padx=(5, 0))

        # Status
        self.status_label = ttk.Label(main_frame, text="",
                                       style="Status.TLabel", wraplength=340)
        self.status_label.pack(anchor=tk.W, pady=(0, 5))

        # Progress bar
        self.progress = ttk.Progressbar(main_frame, mode="indeterminate")
        self.progress.pack(fill=tk.X, pady=(0, 15))

        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X)

        self.btn_send = ttk.Button(btn_frame, text=u"\u2709  Enviar",
                                    command=self._start_send)
        self.btn_send.pack(side=tk.LEFT, padx=(0, 10))

        self.btn_cancel = ttk.Button(btn_frame, text="Cancelar",
                                      command=self._on_close,
                                      style="Secondary.TButton")
        self.btn_cancel.pack(side=tk.LEFT)

    def _start_send(self):
        """Start sending in a background thread."""
        try:
            month = int(self.month_var.get())
            year = int(self.year_var.get())
        except ValueError:
            messagebox.showerror("Erro", "Mês ou ano inválido.")
            return

        self.btn_send.config(state="disabled")
        self.progress.start(15)

        self.send_thread = threading.Thread(
            target=self._send_worker,
            args=(year, month),
            daemon=True,
        )
        self.send_thread.start()

    def _send_worker(self, year, month):
        """Worker thread for sending emails."""
        smtp_config = self.cfg.get("smtp", {})
        to_email = self.cfg.get("accountant_email", "")
        amsoft_paths = self.cfg.get("amsoft_paths", [])

        all_success = True
        for i, amsoft_path in enumerate(amsoft_paths):
            folder = os.path.basename(amsoft_path)
            self._update_status(u"Processando {}/{}: {}...".format(
                i + 1, len(amsoft_paths), folder))

            success = send_for_period(
                amsoft_path=amsoft_path,
                year=year,
                month=month,
                smtp_config=smtp_config,
                to_email=to_email,
                on_status=self._update_status,
                stop_event=self.stop_event,
            )

            if success:
                period = "{:04d}{:02d}".format(year, month)
                cfg = config.load()
                config.set_last_sent(cfg, amsoft_path, period)
            else:
                all_success = False
                if self.stop_event.is_set():
                    break

        # Update UI from main thread
        def finish():
            self.progress.stop()
            if all_success:
                self._update_status(u"\u2713 Todos os envios concluídos com sucesso!")
                messagebox.showinfo("Sucesso", "Envio concluído com sucesso!")
                if self.on_complete:
                    self.on_complete()
                self.destroy()
            elif self.stop_event.is_set():
                self._update_status("Envio cancelado.")
                self.btn_send.config(state="normal")
            else:
                self._update_status(u"\u2717 Falha no envio.")
                self.btn_send.config(state="normal")
                messagebox.showerror("Erro", "Falha no envio de um ou mais pacotes.")

        try:
            self.after(0, finish)
        except Exception:
            pass

    def _update_status(self, text):
        """Update status label (thread-safe)."""
        try:
            self.after(0, lambda: self.status_label.config(text=text))
            if self.on_status:
                self.on_status(text)
        except Exception:
            pass

    def _on_close(self):
        """Handle close."""
        if self.send_thread and self.send_thread.is_alive():
            self.stop_event.set()
            self._update_status("Cancelando envio...")
        else:
            self.destroy()
