from __future__ import annotations

from dataclasses import dataclass
import queue
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from .cli import build_config
from .config import AppConfig
from .core import DownloadSession, NoDownloadableFormatsError, prepare_download_session
from .dependencies import detect_external_tools
from .downloader import MissingRuntimeDependencyError, download_video, load_yt_dlp
from .formats import QualityOption, format_size


@dataclass(frozen=True)
class UiPalette:
    bg: str = "#111315"
    panel: str = "#1a1d21"
    panel_alt: str = "#20242a"
    text: str = "#f5f7fa"
    subtext: str = "#9ca7b4"
    accent: str = "#7dd3fc"
    accent_active: str = "#38bdf8"
    border: str = "#2d333b"


class YouLoadGui:
    def __init__(self) -> None:
        self.config = build_config()
        self.tools = detect_external_tools()
        self.palette = UiPalette()
        self.root = tk.Tk()
        self.root.title("YouLoad")
        self.root.geometry("980x720")
        self.root.minsize(900, 640)
        self.root.configure(bg=self.palette.bg)
        self.root.option_add("*tearOff", False)

        self.result_queue: queue.Queue[tuple[str, object]] = queue.Queue()
        self.session: DownloadSession | None = None
        self.download_error_type = load_yt_dlp()[1]
        self.quality_rows: list[QualityOption] = []

        self.url_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Ready.")
        self.download_dir_var = tk.StringVar(
            value=f"Downloads will be saved to {self.config.download_dir}"
        )
        self.cookie_var = tk.StringVar(value=self._cookie_summary())
        self.selected_quality_var = tk.StringVar(value="No quality loaded.")

        self._configure_style()
        self._build_layout()
        self._bind_shortcuts()
        self.root.after(120, self._poll_queue)

    def _configure_style(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(".", background=self.palette.bg, foreground=self.palette.text)
        style.configure("App.TFrame", background=self.palette.bg)
        style.configure(
            "Panel.TFrame", background=self.palette.panel, borderwidth=1, relief="solid"
        )
        style.configure(
            "Header.TLabel",
            background=self.palette.bg,
            foreground=self.palette.text,
            font=("SF Pro Display", 26, "bold"),
        )
        style.configure(
            "Body.TLabel",
            background=self.palette.bg,
            foreground=self.palette.subtext,
            font=("SF Pro Text", 12),
        )
        style.configure(
            "PanelTitle.TLabel",
            background=self.palette.panel,
            foreground=self.palette.text,
            font=("SF Pro Text", 13, "bold"),
        )
        style.configure(
            "PanelBody.TLabel",
            background=self.palette.panel,
            foreground=self.palette.subtext,
            font=("SF Pro Text", 11),
        )
        style.configure(
            "Action.TButton",
            background=self.palette.accent,
            foreground="#0b1020",
            borderwidth=0,
            focusthickness=0,
            font=("SF Pro Text", 12, "bold"),
            padding=(14, 10),
        )
        style.map(
            "Action.TButton",
            background=[("active", self.palette.accent_active), ("disabled", "#374151")],
            foreground=[("disabled", "#9ca3af")],
        )
        style.configure(
            "Secondary.TButton",
            background=self.palette.panel_alt,
            foreground=self.palette.text,
            borderwidth=0,
            focusthickness=0,
            font=("SF Pro Text", 11, "bold"),
            padding=(12, 9),
        )
        style.map(
            "Secondary.TButton",
            background=[("active", "#2b3138"), ("disabled", "#2a2f35")],
            foreground=[("disabled", "#6b7280")],
        )
        style.configure(
            "Quality.Treeview",
            background=self.palette.panel_alt,
            foreground=self.palette.text,
            fieldbackground=self.palette.panel_alt,
            bordercolor=self.palette.border,
            rowheight=34,
            font=("SF Pro Text", 11),
        )
        style.map(
            "Quality.Treeview",
            background=[("selected", "#0f2942")],
            foreground=[("selected", self.palette.text)],
        )
        style.configure(
            "Quality.Treeview.Heading",
            background=self.palette.panel,
            foreground=self.palette.subtext,
            borderwidth=0,
            relief="flat",
            font=("SF Pro Text", 11, "bold"),
        )
        style.map(
            "Quality.Treeview.Heading",
            background=[("active", self.palette.panel)],
            foreground=[("active", self.palette.text)],
        )

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, style="App.TFrame", padding=24)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer, style="App.TFrame")
        header.pack(fill="x")
        ttk.Label(header, text="YouLoad", style="Header.TLabel").pack(anchor="w")
        ttk.Label(
            header,
            text="A lightweight macOS-style YouTube downloader with bundled ffmpeg and aria2c support.",
            style="Body.TLabel",
            wraplength=760,
        ).pack(anchor="w", pady=(8, 0))

        top_panel = ttk.Frame(outer, style="Panel.TFrame", padding=18)
        top_panel.pack(fill="x", pady=(22, 16))
        ttk.Label(top_panel, text="Video URL", style="PanelTitle.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            top_panel,
            textvariable=self.cookie_var,
            style="PanelBody.TLabel",
            wraplength=420,
        ).grid(row=0, column=1, sticky="e", padx=(16, 0))

        self.url_entry = tk.Entry(
            top_panel,
            textvariable=self.url_var,
            bg=self.palette.panel_alt,
            fg=self.palette.text,
            insertbackground=self.palette.text,
            relief="flat",
            highlightthickness=1,
            highlightbackground=self.palette.border,
            highlightcolor=self.palette.accent,
            font=("SF Pro Text", 13),
        )
        self.url_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(12, 14))

        actions = ttk.Frame(top_panel, style="Panel.TFrame")
        actions.grid(row=2, column=0, columnspan=2, sticky="ew")
        self.load_button = ttk.Button(
            actions,
            text="Load Formats",
            style="Action.TButton",
            command=self.load_formats,
        )
        self.load_button.pack(side="left")
        self.download_button = ttk.Button(
            actions,
            text="Download Selected",
            style="Secondary.TButton",
            command=self.download_selected,
        )
        self.download_button.pack(side="left", padx=(10, 0))
        self.download_button.state(["disabled"])
        self.choose_output_button = ttk.Button(
            actions,
            text="Choose Output Folder",
            style="Secondary.TButton",
            command=self.choose_output_dir,
        )
        self.choose_output_button.pack(side="left", padx=(10, 0))

        ttk.Label(
            top_panel, textvariable=self.download_dir_var, style="PanelBody.TLabel"
        ).grid(row=3, column=0, sticky="w", pady=(12, 0))
        ttk.Label(top_panel, textvariable=self.status_var, style="PanelBody.TLabel").grid(
            row=3, column=1, sticky="e", pady=(12, 0)
        )
        top_panel.columnconfigure(0, weight=1)
        top_panel.columnconfigure(1, weight=1)

        content = ttk.Frame(outer, style="App.TFrame")
        content.pack(fill="both", expand=True)

        quality_panel = ttk.Frame(content, style="Panel.TFrame", padding=16)
        quality_panel.pack(side="left", fill="both", expand=True)
        ttk.Label(
            quality_panel, text="Quality Options", style="PanelTitle.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            quality_panel,
            textvariable=self.selected_quality_var,
            style="PanelBody.TLabel",
            wraplength=520,
        ).pack(anchor="w", pady=(6, 12))

        columns = ("quality", "container", "mode", "size")
        self.tree = ttk.Treeview(
            quality_panel,
            columns=columns,
            show="headings",
            style="Quality.Treeview",
            selectmode="browse",
            height=11,
        )
        self.tree.heading("quality", text="Quality")
        self.tree.heading("container", text="Container")
        self.tree.heading("mode", text="Mode")
        self.tree.heading("size", text="Estimated Size")
        self.tree.column("quality", width=120, anchor="w")
        self.tree.column("container", width=90, anchor="center")
        self.tree.column("mode", width=220, anchor="w")
        self.tree.column("size", width=120, anchor="e")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        log_panel = ttk.Frame(content, style="Panel.TFrame", padding=16)
        log_panel.pack(side="left", fill="both", expand=True, padx=(16, 0))
        ttk.Label(log_panel, text="Activity", style="PanelTitle.TLabel").pack(
            anchor="w"
        )
        ttk.Label(
            log_panel,
            text="The GUI stays responsive while network and download work run in the background.",
            style="PanelBody.TLabel",
            wraplength=320,
        ).pack(anchor="w", pady=(6, 12))

        self.log_text = tk.Text(
            log_panel,
            bg="#0e1013",
            fg=self.palette.text,
            insertbackground=self.palette.text,
            relief="flat",
            padx=14,
            pady=14,
            wrap="word",
            font=("SF Mono", 11),
            highlightthickness=1,
            highlightbackground=self.palette.border,
        )
        self.log_text.pack(fill="both", expand=True)
        self.log_text.configure(state="disabled")

        footer = ttk.Frame(outer, style="App.TFrame")
        footer.pack(fill="x", pady=(16, 0))
        ttk.Label(
            footer,
            text="Tip: if a video requires login, set the YOULOAD_COOKIES_* environment variables before launching the app.",
            style="Body.TLabel",
            wraplength=900,
        ).pack(anchor="w")

        self.url_entry.focus_set()
        self._append_log("YouLoad GUI ready.")
        self._append_log(
            f"ffmpeg: {'bundled/system available' if self.tools.has_ffmpeg else 'not found'}"
        )
        self._append_log(
            f"aria2c: {'bundled/system available' if self.tools.has_aria2c else 'not found'}"
        )

    def _bind_shortcuts(self) -> None:
        # Bind at the widget-class layer so macOS default class bindings
        # do not run first and cause duplicate paste/cut/copy handling.
        entry_shortcuts = {
            "<Command-a>": self._handle_select_all,
            "<Command-A>": self._handle_select_all,
            "<Command-c>": self._handle_copy,
            "<Command-C>": self._handle_copy,
            "<Command-v>": self._handle_paste,
            "<Command-V>": self._handle_paste,
            "<Command-x>": self._handle_cut,
            "<Command-X>": self._handle_cut,
            "<Command-z>": self._handle_undo,
            "<Command-Z>": self._handle_undo,
            "<Shift-Command-z>": self._handle_redo,
            "<Shift-Command-Z>": self._handle_redo,
        }
        text_shortcuts = dict(entry_shortcuts)
        tree_shortcuts = {
            "<Command-a>": self._handle_select_all,
            "<Command-A>": self._handle_select_all,
            "<Command-c>": self._handle_copy,
            "<Command-C>": self._handle_copy,
        }

        for sequence, handler in entry_shortcuts.items():
            self.root.bind_class("Entry", sequence, handler)
        for sequence, handler in text_shortcuts.items():
            self.root.bind_class("Text", sequence, handler)
        for sequence, handler in tree_shortcuts.items():
            self.root.bind_class("Treeview", sequence, handler)

    def _cookie_summary(self) -> str:
        cookies = self.config.cookies
        if cookies.cookie_file is not None:
            return f"Cookies: file {cookies.cookie_file}"
        if cookies.browser is not None:
            label = f"Cookies: browser {cookies.browser}"
            if cookies.profile:
                label += f" ({cookies.profile})"
            return label
        return "Cookies: none configured"

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _focused_widget(self) -> tk.Misc | None:
        return self.root.focus_get()

    def _dispatch_to_focus(self, virtual_event: str) -> str:
        widget = self._focused_widget()
        if widget is None:
            return "break"
        try:
            widget.event_generate(virtual_event)
        except tk.TclError:
            return "break"
        return "break"

    def _copy_text_to_clipboard(self, text: str) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(text)

    def _handle_copy(self, _event: object | None = None) -> str:
        widget = self._focused_widget()
        if widget is None:
            return "break"
        try:
            if isinstance(widget, tk.Entry):
                if widget.selection_present():
                    self._copy_text_to_clipboard(widget.selection_get())
            elif isinstance(widget, tk.Text):
                if widget.tag_ranges("sel"):
                    self._copy_text_to_clipboard(widget.get("sel.first", "sel.last"))
            else:
                widget.event_generate("<<Copy>>")
        except tk.TclError:
            return "break"
        return "break"

    def _handle_paste(self, _event: object | None = None) -> str:
        widget = self._focused_widget()
        if widget is None:
            return "break"
        try:
            clipboard_text = self.root.clipboard_get()
            if isinstance(widget, tk.Entry):
                if widget.selection_present():
                    widget.delete("sel.first", "sel.last")
                widget.insert("insert", clipboard_text)
            elif isinstance(widget, tk.Text):
                widget.insert("insert", clipboard_text)
            else:
                widget.event_generate("<<Paste>>")
        except tk.TclError:
            return "break"
        return "break"

    def _handle_cut(self, _event: object | None = None) -> str:
        widget = self._focused_widget()
        if widget is None:
            return "break"
        try:
            if isinstance(widget, tk.Entry):
                if widget.selection_present():
                    self._copy_text_to_clipboard(widget.selection_get())
                    widget.delete("sel.first", "sel.last")
            elif isinstance(widget, tk.Text):
                if widget.tag_ranges("sel"):
                    self._copy_text_to_clipboard(widget.get("sel.first", "sel.last"))
                    widget.delete("sel.first", "sel.last")
            else:
                widget.event_generate("<<Cut>>")
        except tk.TclError:
            return "break"
        return "break"

    def _handle_undo(self, _event: object | None = None) -> str:
        return self._dispatch_to_focus("<<Undo>>")

    def _handle_redo(self, _event: object | None = None) -> str:
        return self._dispatch_to_focus("<<Redo>>")

    def _handle_select_all(self, _event: object | None = None) -> str:
        widget = self._focused_widget()
        if widget is None:
            return "break"
        if isinstance(widget, tk.Entry):
            widget.selection_range(0, "end")
            widget.icursor("end")
        elif isinstance(widget, tk.Text):
            widget.tag_add("sel", "1.0", "end-1c")
            widget.mark_set("insert", "end-1c")
            widget.see("insert")
        elif isinstance(widget, ttk.Treeview):
            children = widget.get_children()
            if children:
                widget.selection_set(children)
                widget.focus(children[0])
        return "break"

    def _set_busy(self, busy: bool, status: str) -> None:
        self.status_var.set(status)
        if busy:
            self.load_button.state(["disabled"])
            self.download_button.state(["disabled"])
            self.choose_output_button.state(["disabled"])
            self.url_entry.configure(state="disabled")
        else:
            self.load_button.state(["!disabled"])
            self.choose_output_button.state(["!disabled"])
            self.url_entry.configure(state="normal")
            if self.quality_rows:
                self.download_button.state(["!disabled"])
            else:
                self.download_button.state(["disabled"])

    def choose_output_dir(self) -> None:
        selected_dir = filedialog.askdirectory(
            parent=self.root,
            mustexist=False,
            initialdir=str(self.config.download_dir),
            title="Choose Output Folder",
        )
        if not selected_dir:
            self._append_log("Output folder selection cancelled.")
            return

        self.config = self.config.with_download_dir(Path(selected_dir).expanduser())
        self.download_dir_var.set(f"Downloads will be saved to {self.config.download_dir}")
        self.status_var.set("Output folder updated.")
        self._append_log(f"Output folder set to {self.config.download_dir}")

    def _run_background(self, name: str, target) -> None:
        thread = threading.Thread(
            target=lambda: self._background_wrapper(name, target), daemon=True
        )
        thread.start()

    def _background_wrapper(self, name: str, target) -> None:
        try:
            result = target()
        except Exception as exc:
            self.result_queue.put((f"{name}_error", exc))
        else:
            self.result_queue.put((f"{name}_success", result))

    def load_formats(self) -> None:
        url = self.url_var.get().strip()
        if not url:
            self.status_var.set("Enter a URL first.")
            self._append_log("No URL entered.")
            return

        self._set_busy(True, "Loading video formats...")
        self._append_log(f"Loading formats for {url}")
        self._run_background(
            "load", lambda: prepare_download_session(url, self.config, self.tools)
        )

    def download_selected(self) -> None:
        if self.session is None:
            self.status_var.set("Load formats first.")
            return

        selection = self.tree.selection()
        if not selection:
            self.status_var.set("Select a quality option first.")
            return

        option = self.quality_rows[int(selection[0])]
        self._set_busy(True, "Downloading...")
        self._append_log(
            f"Starting download: {option.height}p {option.ext} ({option.label})"
        )
        self._run_background(
            "download",
            lambda: download_video(self.session.url, option, self.config, self.tools),
        )

    def _poll_queue(self) -> None:
        while True:
            try:
                event, payload = self.result_queue.get_nowait()
            except queue.Empty:
                break
            self._handle_event(event, payload)
        self.root.after(120, self._poll_queue)

    def _handle_event(self, event: str, payload: object) -> None:
        if event == "load_success":
            self._handle_load_success(payload)
        elif event == "download_success":
            self._handle_download_success()
        elif event == "load_error":
            self._handle_error(payload, during="load")
        elif event == "download_error":
            self._handle_error(payload, during="download")

    def _handle_load_success(self, payload: object) -> None:
        assert isinstance(payload, DownloadSession)
        self.session = payload
        self.quality_rows = list(payload.options)
        self.tree.delete(*self.tree.get_children())
        for index, option in enumerate(payload.options):
            fps_suffix = f", {option.fps}fps" if option.fps else ""
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    f"{option.height}p{fps_suffix}",
                    option.ext or "unknown",
                    option.label,
                    format_size(option.filesize),
                ),
            )

        self.selected_quality_var.set(
            f"{payload.title} · {len(payload.options)} quality option(s) loaded"
        )
        self._append_log(f"Loaded {len(payload.options)} quality option(s).")
        if payload.hidden_video_only and not self.tools.has_ffmpeg:
            self._append_log(
                "Some higher-quality video-only streams are hidden because ffmpeg is unavailable."
            )
        if payload.options:
            self.tree.selection_set("0")
            self.tree.focus("0")
            self._on_tree_select()
            self.download_button.state(["!disabled"])
        self._set_busy(False, "Formats loaded.")

    def _handle_download_success(self) -> None:
        self._append_log("Download finished successfully.")
        self._set_busy(False, f"Saved to {self.config.download_dir}")

    def _handle_error(self, payload: object, *, during: str) -> None:
        self._set_busy(False, "Ready.")
        if isinstance(payload, MissingRuntimeDependencyError):
            self._append_log(str(payload))
            self.status_var.set("Missing runtime dependency.")
            return
        if isinstance(payload, NoDownloadableFormatsError):
            self._append_log(str(payload))
            self.status_var.set("No downloadable formats found.")
            return
        if isinstance(payload, self.download_error_type):
            prefix = (
                "Failed to read video information"
                if during == "load"
                else "Download failed"
            )
            self._append_log(f"{prefix}: {payload}")
            self.status_var.set(prefix + ".")
            if not self.config.cookies.enabled:
                self._append_log(
                    "Tip: configure YOULOAD_COOKIES_BROWSER or YOULOAD_COOKIE_FILE for videos that require authentication."
                )
            return

        self._append_log(f"Unexpected error: {payload!r}")
        self.status_var.set("Unexpected error.")

    def _on_tree_select(self, _event: object | None = None) -> None:
        selection = self.tree.selection()
        if not selection:
            return
        option = self.quality_rows[int(selection[0])]
        merge_mode = "merged audio/video" if option.requires_merge else "single-file stream"
        self.selected_quality_var.set(
            f"Selected: {option.height}p, {option.ext}, {merge_mode}, {format_size(option.filesize)}"
        )

    def run(self) -> int:
        self.root.mainloop()
        return 0


def main() -> int:
    app = YouLoadGui()
    return app.run()


run = main
