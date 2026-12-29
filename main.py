"""Visual autoexec.cfg configurator for Left 4 Dead 2."""

import os
import sys
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from typing import Callable, Dict, List, Optional, Tuple

from cfg_generator import (
    export_profile_json,
    generate_autoexec_text,
    import_profile_json,
    save_autoexec_file,
)
from l4d2_commands import (
    AutoexecConfig,
    GLOW_DEFINITIONS,
    NETWORK_PRESETS,
)
from steam_finder import find_l4d2_cfg_dir

# Modern Obsidian + Fiery Orange-Red Palette
BG_SIDEBAR = "#141418"
BG_MAIN = "#1A1A1F"
BG_CARD = "#222228"
BG_CARD_BORDER = "#2D2D36"
BG_CONTROL = "#2A2A33"
BG_CONTROL_HOVER = "#34343F"
BG_NAV_ACTIVE = "#25252E"
BG_NAV_HOVER = "#1E1E25"
BG_PREVIEW = "#141419"

FG_TEXT = "#F2F2F5"
FG_SECONDARY = "#B4B4C0"
FG_MUTED = "#767684"
DIVIDER = "#2A2A33"

ACCENT = "#E84A27"
ACCENT_HOVER = "#FF5C38"
ACCENT_DARK = "#B8381C"
TRACK_OFF = "#35353F"
THUMB_COLOR = "#EAEAEF"


def _round_rect(canvas: tk.Canvas, x1: float, y1: float, x2: float, y2: float, r: float, **kwargs) -> int:
    """Draw a smooth rounded rectangle on a Tkinter Canvas."""
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


def _contrast_fg(hex_color: str) -> str:
    """Return black or white text color depending on background luminance."""
    c = hex_color.lstrip("#")
    if len(c) != 6:
        return "#000000"
    try:
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except ValueError:
        return "#000000"
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return "#111114" if lum > 140 else "#FFFFFF"


class ToggleSwitch(tk.Canvas):
    """Pill-shaped toggle switch matching the dark orange-red UI reference."""

    def __init__(
        self,
        parent: tk.Widget,
        variable: tk.BooleanVar,
        command: Optional[Callable[[], None]] = None,
        bg: str = BG_CARD,
        width: int = 44,
        height: int = 22,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.var = variable
        self.command = command
        self._cw = width
        self._ch = height
        self.bind("<Button-1>", self._toggle)
        self.var.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _toggle(self, _event: tk.Event) -> None:
        self.var.set(not self.var.get())
        if self.command:
            self.command()

    def _draw(self) -> None:
        self.delete("all")
        on = bool(self.var.get())
        track_color = ACCENT if on else TRACK_OFF
        _round_rect(self, 1, 1, self._cw - 1, self._ch - 1, (self._ch - 2) / 2, fill=track_color, outline="")
        pad = 3
        d = self._ch - pad * 2
        x = (self._cw - d - pad) if on else pad
        self.create_oval(x, pad, x + d, pad + d, fill=THUMB_COLOR if on else "#9E9EAA", outline="")


class AccentSlider(tk.Canvas):
    """Sleek horizontal slider with active accent track and circular thumb."""

    def __init__(
        self,
        parent: tk.Widget,
        variable: tk.Variable,
        from_: float,
        to: float,
        resolution: float,
        command: Optional[Callable[[], None]] = None,
        bg: str = BG_CARD,
        width: int = 190,
        height: int = 24,
    ) -> None:
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.var = variable
        self.from_ = float(from_)
        self.to = float(to)
        self.resolution = float(resolution)
        self.command = command
        self._cw = width
        self._ch = height
        self._pad = 9
        self._dragging = False

        self.bind("<Button-1>", self._on_click)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Configure>", self._on_configure)
        self.var.trace_add("write", lambda *_: self._draw())
        self._draw()

    def _on_configure(self, event: tk.Event) -> None:
        if event.width > 40:
            self._cw = event.width
            self._draw()

    def _value_to_x(self, val: float) -> float:
        span = self.to - self.from_
        if span <= 0:
            return self._pad
        frac = max(0.0, min(1.0, (val - self.from_) / span))
        return self._pad + frac * (self._cw - 2 * self._pad)

    def _x_to_value(self, x: float) -> float:
        usable = max(1.0, self._cw - 2 * self._pad)
        frac = max(0.0, min(1.0, (x - self._pad) / usable))
        raw = self.from_ + frac * (self.to - self.from_)
        if self.resolution > 0:
            steps = round((raw - self.from_) / self.resolution)
            raw = self.from_ + steps * self.resolution
        raw = max(self.from_, min(self.to, raw))
        if isinstance(self.var, tk.IntVar):
            return int(round(raw))
        return round(raw, 4)

    def _apply_x(self, x: float) -> None:
        new_val = self._x_to_value(x)
        if self.var.get() != new_val:
            self.var.set(new_val)
            if self.command:
                self.command()

    def _on_click(self, event: tk.Event) -> None:
        self._dragging = True
        self._apply_x(event.x)

    def _on_drag(self, event: tk.Event) -> None:
        if self._dragging:
            self._apply_x(event.x)

    def _on_release(self, _event: tk.Event) -> None:
        self._dragging = False

    def _draw(self) -> None:
        self.delete("all")
        cy = self._ch / 2
        track_h = 5
        y1 = cy - track_h / 2
        y2 = cy + track_h / 2
        try:
            val = float(self.var.get())
        except (tk.TclError, ValueError):
            val = self.from_
        x = self._value_to_x(val)

        # Inactive background track
        _round_rect(self, self._pad, y1, self._cw - self._pad, y2, track_h / 2, fill=TRACK_OFF, outline="")
        # Active accent fill
        if x > self._pad + 2:
            _round_rect(self, self._pad, y1, x, y2, track_h / 2, fill=ACCENT, outline="")
        # Thumb
        r = 7
        self.create_oval(x - r, cy - r, x + r, cy + r, fill=THUMB_COLOR, outline=BG_CARD, width=1.5)


class CardSection(tk.Frame):
    """Elevated dark card container with optional subtle border."""

    def __init__(self, parent: tk.Widget, **kwargs) -> None:
        super().__init__(
            parent,
            bg=BG_CARD,
            highlightbackground=BG_CARD_BORDER,
            highlightthickness=1,
            **kwargs,
        )


class L4D2AutoexecApp:
    """Main Tkinter application for L4D2 autoexec.cfg visual configuration."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("L4D2 Autoexec Configurator")
        self.root.geometry("1080x670")
        self.root.minsize(960, 600)
        self.root.configure(bg=BG_MAIN)
        self._set_window_icon()

        self.cfg = AutoexecConfig()
        detected_dir = find_l4d2_cfg_dir() or ""
        self.cfg_dir_var = tk.StringVar(value=detected_dir)
        self.search_var = tk.StringVar()
        self.active_page = "glows"
        self.preview_visible = True

        # Tk variables for Network
        self.cmdrate_var = tk.IntVar(value=self.cfg.cl_cmdrate)
        self.updaterate_var = tk.IntVar(value=self.cfg.cl_updaterate)
        self.interp_var = tk.DoubleVar(value=self.cfg.cl_interp)
        self.interp_ratio_var = tk.IntVar(value=self.cfg.cl_interp_ratio)
        self.rate_var = tk.IntVar(value=self.cfg.rate)

        # Tk variables for Camera / HUD / Crosshair
        self.fov_var = tk.IntVar(value=self.cfg.cl_viewmodelfovsurvivor)
        self.gamma_var = tk.DoubleVar(value=self.cfg.mat_monitorgamma)
        self.netgraph_var = tk.IntVar(value=self.cfg.net_graph)
        self.ch_alpha_var = tk.IntVar(value=self.cfg.cl_crosshair_alpha)
        self.ch_thick_var = tk.IntVar(value=self.cfg.cl_crosshair_thickness)
        self.ch_dyn_var = tk.BooleanVar(value=bool(self.cfg.cl_crosshair_dynamic))

        # Bind inputs
        self.bind_key_var = tk.StringVar()
        self.bind_cmd_var = tk.StringVar()

        # Widget registries
        self.nav_items: Dict[str, Tuple[tk.Frame, tk.Frame, tk.Label, tk.Label]] = {}
        self.pages: Dict[str, tk.Frame] = {}
        self.glow_buttons: Dict[str, tk.Button] = {}
        self.glow_rows: List[Tuple[str, tk.Frame]] = []
        self.value_labels: Dict[str, Tuple[tk.Label, str]] = {}
        self.preset_buttons: Dict[str, tk.Button] = {}
        self.ch_color_btn: Optional[tk.Button] = None
        self.active_preset: Optional[str] = None

        self._build_ui()
        self._sync_vars_to_ui()
        self._show_page("glows")
        self._refresh_preview()

        self.search_var.trace_add("write", lambda *_: self._apply_search_filter())

    def _set_window_icon(self) -> None:
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_dir, "app_icon.ico")
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except tk.TclError:
                pass

    # ------------------------------------------------------------------
    # Shell Layout
    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        # Left Sidebar
        sidebar = tk.Frame(self.root, bg=BG_SIDEBAR, width=228)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)
        tk.Frame(self.root, bg="#22222B", width=1).pack(side="left", fill="y")

        self._build_sidebar(sidebar)

        # Right Workspace (Topbar + Body + Bottom Bar)
        workspace = tk.Frame(self.root, bg=BG_MAIN)
        workspace.pack(side="right", fill="both", expand=True)

        self._build_topbar(workspace)

        # Body split: Center Pages | Right Preview Drawer
        body = tk.Frame(workspace, bg=BG_MAIN, padx=18, pady=6)
        body.pack(fill="both", expand=True)

        self.pages_container = tk.Frame(body, bg=BG_MAIN)
        self.pages_container.pack(side="left", fill="both", expand=True)

        self.preview_panel = CardSection(body, width=320)
        self.preview_panel.pack(side="right", fill="y", padx=(14, 0))
        self.preview_panel.pack_propagate(False)
        self._build_preview_drawer(self.preview_panel)

        # Build pages
        self.pages["glows"] = self._build_glows_page(self.pages_container)
        self.pages["network"] = self._build_network_page(self.pages_container)
        self.pages["camera"] = self._build_camera_page(self.pages_container)
        self.pages["binds"] = self._build_binds_page(self.pages_container)
        self.pages["preview"] = self._build_full_preview_page(self.pages_container)
        self.pages["steam"] = self._build_steam_page(self.pages_container)

        # Bottom Status / Save Bar
        self._build_bottom_bar(workspace)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        # Brand header with orange-red underline
        brand = tk.Frame(parent, bg=BG_SIDEBAR, padx=20, pady=24)
        brand.pack(fill="x")
        tk.Label(
            brand,
            text="L4D2 AUTOEXEC",
            bg=BG_SIDEBAR,
            fg=FG_TEXT,
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="center")
        tk.Frame(brand, bg=ACCENT, height=2, width=82).pack(anchor="center", pady=(6, 0))

        # Section 1: Main Config
        self._add_nav_item(parent, "glows", "◎", "Glows / Contornos", lambda: self._show_page("glows"))
        self._add_nav_item(parent, "network", "⇄", "Red / Rates", lambda: self._show_page("network"))
        self._add_nav_item(parent, "camera", "⊕", "Cámara y Mira", lambda: self._show_page("camera"))
        self._add_nav_item(parent, "binds", "⌘", "Binds Rápidos", lambda: self._show_page("binds"))

        self._sidebar_divider(parent)

        # Section 2: Files & Preview
        self._add_nav_item(parent, "preview", "◫", "Vista previa CFG", lambda: self._show_page("preview"))
        self._add_nav_item(parent, "import", "↓", "Importar JSON", self._import_json, selectable=False)
        self._add_nav_item(parent, "export", "↑", "Exportar JSON", self._export_json, selectable=False)

        self._sidebar_divider(parent)

        # Section 3: System
        self._add_nav_item(parent, "steam", "⚙", "Ruta Steam CFG", lambda: self._show_page("steam"))

        # Subtle version footer
        footer = tk.Frame(parent, bg=BG_SIDEBAR, padx=20, pady=16)
        footer.pack(side="bottom", fill="x")
        tk.Label(
            footer,
            text="Left 4 Dead 2  •  v2.0",
            bg=BG_SIDEBAR,
            fg="#52525E",
            font=("Segoe UI", 8),
        ).pack(anchor="w")

    def _sidebar_divider(self, parent: tk.Frame) -> None:
        tk.Frame(parent, bg="#22222A", height=1).pack(fill="x", padx=20, pady=12)

    def _add_nav_item(
        self,
        parent: tk.Frame,
        key: str,
        icon_text: str,
        label_text: str,
        command: Callable[[], None],
        selectable: bool = True,
    ) -> None:
        row = tk.Frame(parent, bg=BG_SIDEBAR, cursor="hand2")
        row.pack(fill="x", padx=12, pady=2)

        indicator = tk.Frame(row, bg=BG_SIDEBAR, width=3, height=34)
        indicator.pack(side="left", fill="y")

        icon_lbl = tk.Label(
            row,
            text=icon_text,
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
            font=("Segoe UI Symbol", 11),
            width=3,
            anchor="center",
            cursor="hand2",
        )
        icon_lbl.pack(side="left", pady=7)

        text_lbl = tk.Label(
            row,
            text=label_text,
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            cursor="hand2",
        )
        text_lbl.pack(side="left", fill="x", expand=True, pady=7)

        widgets = (row, icon_lbl, text_lbl)

        def on_enter(_e: tk.Event) -> None:
            if not (selectable and self.active_page == key):
                for w in widgets:
                    w.configure(bg=BG_NAV_HOVER)
                indicator.configure(bg=BG_NAV_HOVER)
                text_lbl.configure(fg=FG_SECONDARY)
                icon_lbl.configure(fg=FG_SECONDARY)

        def on_leave(_e: tk.Event) -> None:
            if not (selectable and self.active_page == key):
                for w in widgets:
                    w.configure(bg=BG_SIDEBAR)
                indicator.configure(bg=BG_SIDEBAR)
                text_lbl.configure(fg=FG_MUTED)
                icon_lbl.configure(fg=FG_MUTED)

        for w in (row, indicator, icon_lbl, text_lbl):
            w.bind("<Button-1>", lambda _e: command())
            w.bind("<Enter>", on_enter)
            w.bind("<Leave>", on_leave)

        if selectable:
            self.nav_items[key] = (row, indicator, icon_lbl, text_lbl)

    def _update_nav_highlight(self, active_key: str) -> None:
        for key, (row, indicator, icon_lbl, text_lbl) in self.nav_items.items():
            if key == active_key:
                row.configure(bg=BG_NAV_ACTIVE)
                indicator.configure(bg=ACCENT)
                icon_lbl.configure(bg=BG_NAV_ACTIVE, fg=ACCENT)
                text_lbl.configure(bg=BG_NAV_ACTIVE, fg=FG_TEXT, font=("Segoe UI", 9, "bold"))
            else:
                row.configure(bg=BG_SIDEBAR)
                indicator.configure(bg=BG_SIDEBAR)
                icon_lbl.configure(bg=BG_SIDEBAR, fg=FG_MUTED)
                text_lbl.configure(bg=BG_SIDEBAR, fg=FG_MUTED, font=("Segoe UI", 9))

    def _build_topbar(self, parent: tk.Frame) -> None:
        bar = tk.Frame(parent, bg=BG_MAIN, padx=18, pady=14)
        bar.pack(fill="x")

        # Quick settings icon button (opens Steam CFG page)
        self._make_icon_btn(bar, "⚙", lambda: self._show_page("steam")).pack(side="left", padx=(0, 8))

        # Search input container
        search_box = tk.Frame(
            bar,
            bg=BG_CARD,
            highlightbackground=BG_CARD_BORDER,
            highlightthickness=1,
            padx=10,
            pady=5,
        )
        search_box.pack(side="left", fill="x", expand=True, padx=(0, 8))

        tk.Label(search_box, text="⌕", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI Symbol", 11)).pack(
            side="left", padx=(0, 6)
        )
        self.search_entry = tk.Entry(
            search_box,
            textvariable=self.search_var,
            bg=BG_CARD,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Segoe UI", 9),
        )
        self.search_entry.pack(side="left", fill="x", expand=True)

        # Toggle Preview Drawer button
        self.toggle_preview_btn = self._make_icon_btn(bar, "◫", self._toggle_preview_drawer)
        self.toggle_preview_btn.pack(side="left", padx=(0, 8))

        # Folder button
        self._make_icon_btn(bar, "📁", self._browse_cfg_dir).pack(side="left", padx=(0, 8))

        # Primary Save CTA
        save_btn = tk.Button(
            bar,
            text="Guardar autoexec.cfg",
            command=self._save_to_l4d2,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_HOVER,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=14,
            pady=7,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        )
        save_btn.pack(side="right")
        save_btn.bind("<Enter>", lambda _e: save_btn.configure(bg=ACCENT_HOVER))
        save_btn.bind("<Leave>", lambda _e: save_btn.configure(bg=ACCENT))

    def _make_icon_btn(self, parent: tk.Widget, text: str, command: Callable[[], None]) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=BG_CARD,
            fg=FG_SECONDARY,
            activebackground=BG_CONTROL_HOVER,
            activeforeground=FG_TEXT,
            relief="flat",
            width=3,
            pady=5,
            cursor="hand2",
            highlightbackground=BG_CARD_BORDER,
            highlightthickness=1,
            font=("Segoe UI Symbol", 10),
        )
        btn.bind("<Enter>", lambda _e: btn.configure(bg=BG_CONTROL_HOVER, fg=FG_TEXT))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=BG_CARD, fg=FG_SECONDARY))
        return btn

    def _build_bottom_bar(self, parent: tk.Frame) -> None:
        bar = tk.Frame(parent, bg=BG_SIDEBAR, padx=18, pady=9)
        bar.pack(fill="x", side="bottom")
        tk.Frame(parent, bg="#22222B", height=1).pack(fill="x", side="bottom")

        tk.Label(bar, text="CFG:", bg=BG_SIDEBAR, fg=ACCENT, font=("Segoe UI", 8, "bold")).pack(
            side="left", padx=(0, 6)
        )
        path_lbl = tk.Label(
            bar,
            textvariable=self.cfg_dir_var,
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
            font=("Consolas", 8),
            anchor="w",
        )
        path_lbl.pack(side="left", fill="x", expand=True)

        self.status_lbl = tk.Label(
            bar,
            text="Listo",
            bg=BG_SIDEBAR,
            fg=FG_MUTED,
            font=("Segoe UI", 8),
        )
        self.status_lbl.pack(side="right", padx=(10, 0))

    # ------------------------------------------------------------------
    # Preview Drawer & Full Preview Page
    # ------------------------------------------------------------------
    def _build_preview_drawer(self, parent: tk.Frame) -> None:
        hdr = tk.Frame(parent, bg=BG_CARD, padx=12, pady=10)
        hdr.pack(fill="x")
        tk.Label(hdr, text="autoexec.cfg", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9, "bold")).pack(side="left")
        tk.Label(hdr, text="EN VIVO", bg=BG_CARD, fg=ACCENT, font=("Segoe UI", 7, "bold")).pack(side="right")
        tk.Frame(parent, bg=DIVIDER, height=1).pack(fill="x")

        self.preview_text = self._create_code_text(parent)
        self.preview_text.pack(fill="both", expand=True, padx=1, pady=1)

    def _build_full_preview_page(self, parent: tk.Frame) -> tk.Frame:
        page = tk.Frame(parent, bg=BG_MAIN)
        self._page_header(page, "Vista previa de autoexec.cfg", "Resultado exacto que se escribirá en Left 4 Dead 2.")
        card = CardSection(page)
        card.pack(fill="both", expand=True)
        self.full_preview_text = self._create_code_text(card)
        self.full_preview_text.pack(fill="both", expand=True, padx=1, pady=1)
        return page

    def _create_code_text(self, parent: tk.Widget) -> tk.Text:
        txt = tk.Text(
            parent,
            bg=BG_PREVIEW,
            fg="#D4D4DC",
            insertbackground=ACCENT,
            relief="flat",
            font=("Consolas", 8),
            wrap="none",
            padx=10,
            pady=8,
            borderwidth=0,
        )
        txt.tag_configure("comment", foreground="#686878")
        txt.tag_configure("cmd", foreground="#F2F2F5")
        txt.tag_configure("accent", foreground=ACCENT)
        txt.tag_configure("val", foreground="#9ECBFF")
        return txt

    def _toggle_preview_drawer(self) -> None:
        self.preview_visible = not self.preview_visible
        if self.preview_visible and self.active_page != "preview":
            self.preview_panel.pack(side="right", fill="y", padx=(14, 0))
        else:
            self.preview_panel.pack_forget()

    # ------------------------------------------------------------------
    # Pages
    # ------------------------------------------------------------------
    def _page_header(self, parent: tk.Frame, title: str, subtitle: str) -> None:
        box = tk.Frame(parent, bg=BG_MAIN)
        box.pack(fill="x", pady=(2, 10))
        tk.Label(box, text=title, bg=BG_MAIN, fg=FG_TEXT, font=("Segoe UI", 12, "bold")).pack(anchor="w")
        tk.Label(box, text=subtitle, bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))

    def _section_title(self, parent: tk.Frame, text: str) -> None:
        tk.Label(parent, text=text, bg=BG_MAIN, fg=FG_MUTED, font=("Segoe UI", 9)).pack(
            anchor="w", pady=(10, 5)
        )

    def _build_glows_page(self, parent: tk.Frame) -> tk.Frame:
        page = tk.Frame(parent, bg=BG_MAIN)
        self._page_header(
            page,
            "Glows y Contornos",
            "Personaliza los colores de contorno visibles a través de paredes.",
        )

        self._section_title(page, "Colores de entidades")
        card = CardSection(page)
        card.pack(fill="x")

        for idx, (prefix, label, default_hex) in enumerate(GLOW_DEFINITIONS):
            if idx > 0:
                tk.Frame(card, bg=DIVIDER, height=1).pack(fill="x", padx=14)
            row = tk.Frame(card, bg=BG_CARD, padx=14, pady=9)
            row.pack(fill="x")

            tk.Label(row, text=label, bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).pack(side="left")

            hex_col = self.cfg.glows.get(prefix, default_hex)
            btn = tk.Button(
                row,
                text=hex_col,
                bg=hex_col,
                fg=_contrast_fg(hex_col),
                width=11,
                relief="flat",
                cursor="hand2",
                font=("Consolas", 8, "bold"),
                pady=3,
                command=lambda p=prefix: self._pick_glow_color(p),
            )
            btn.pack(side="right")
            self.glow_buttons[prefix] = btn
            self.glow_rows.append((label.lower(), row))

        # Action row
        actions = tk.Frame(page, bg=BG_MAIN, pady=12)
        actions.pack(fill="x")
        reset_btn = self._make_secondary_btn(actions, "Restaurar colores originales", self._reset_glows)
        reset_btn.pack(side="right")
        return page

    def _build_network_page(self, parent: tk.Frame) -> tk.Frame:
        page = tk.Frame(parent, bg=BG_MAIN)
        self._page_header(
            page,
            "Red / Rates",
            "Ajusta tickrate, interpolación y ancho de banda para partidas más fluidas.",
        )

        self._section_title(page, "Presets rápidos")
        preset_card = CardSection(page, padx=12, pady=10)
        preset_card.pack(fill="x")

        preset_row = tk.Frame(preset_card, bg=BG_CARD)
        preset_row.pack(fill="x")
        for name in NETWORK_PRESETS:
            btn = tk.Button(
                preset_row,
                text=name,
                command=lambda n=name: self._apply_network_preset(n),
                bg=BG_CONTROL,
                fg=FG_TEXT,
                activebackground=ACCENT,
                activeforeground="#FFFFFF",
                relief="flat",
                padx=10,
                pady=6,
                cursor="hand2",
                font=("Segoe UI", 8, "bold"),
            )
            btn.pack(side="left", padx=(0, 6))
            self.preset_buttons[name] = btn

        self._section_title(page, "Parámetros de conexión")
        card = CardSection(page)
        card.pack(fill="x")

        self._add_slider_row(card, "cl_cmdrate", self.cmdrate_var, 20, 100, 10, "cmdrate", first=True)
        self._add_slider_row(card, "cl_updaterate", self.updaterate_var, 20, 100, 10, "updaterate")
        self._add_slider_row(card, "cl_interp", self.interp_var, 0.0, 0.1, 0.005, "interp", fmt="{:.3f}")
        self._add_slider_row(card, "cl_interp_ratio", self.interp_ratio_var, 0, 2, 1, "interp_ratio")
        self._add_slider_row(card, "rate", self.rate_var, 10000, 100000, 5000, "rate")
        return page

    def _build_camera_page(self, parent: tk.Frame) -> tk.Frame:
        page = tk.Frame(parent, bg=BG_MAIN)
        self._page_header(
            page,
            "Cámara y Mira",
            "Configura FOV, gamma, estadísticas de red y la mira nativa.",
        )

        self._section_title(page, "Visual y HUD")
        cam_card = CardSection(page)
        cam_card.pack(fill="x")

        self._add_slider_row(cam_card, "FOV brazos (51 def.)", self.fov_var, 40, 100, 1, "fov", first=True)
        self._add_slider_row(
            cam_card, "Brillo gamma (menor = más luz)", self.gamma_var, 1.6, 2.6, 0.1, "gamma", fmt="{:.1f}"
        )
        self._add_slider_row(cam_card, "net_graph (0=off, 1-4)", self.netgraph_var, 0, 4, 1, "netgraph")

        self._section_title(page, "Mira nativa de L4D2")
        ch_card = CardSection(page)
        ch_card.pack(fill="x")

        col_row = tk.Frame(ch_card, bg=BG_CARD, padx=14, pady=10)
        col_row.pack(fill="x")
        tk.Label(col_row, text="Color de mira", bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).pack(side="left")
        self.ch_color_btn = tk.Button(
            col_row,
            text=self.cfg.crosshair_color,
            bg=self.cfg.crosshair_color,
            fg=_contrast_fg(self.cfg.crosshair_color),
            width=11,
            relief="flat",
            cursor="hand2",
            font=("Consolas", 8, "bold"),
            pady=3,
            command=self._pick_crosshair_color,
        )
        self.ch_color_btn.pack(side="right")

        self._add_slider_row(ch_card, "Opacidad de mira", self.ch_alpha_var, 0, 255, 5, "ch_alpha")
        self._add_slider_row(ch_card, "Grosor de mira", self.ch_thick_var, 1, 5, 1, "ch_thick")

        tk.Frame(ch_card, bg=DIVIDER, height=1).pack(fill="x", padx=14)
        dyn_row = tk.Frame(ch_card, bg=BG_CARD, padx=14, pady=10)
        dyn_row.pack(fill="x")
        tk.Label(
            dyn_row,
            text="Mira dinámica (se abre al disparar/moverse)",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 9),
        ).pack(side="left")
        ToggleSwitch(dyn_row, self.ch_dyn_var, command=self._on_ui_change, bg=BG_CARD).pack(side="right")
        return page

    def _build_binds_page(self, parent: tk.Frame) -> tk.Frame:
        page = tk.Frame(parent, bg=BG_MAIN)
        self._page_header(page, "Binds Rápidos", "Asigna teclas a comandos de consola para acceso rápido.")

        self._section_title(page, "Binds activos")
        list_card = CardSection(page, padx=10, pady=10)
        list_card.pack(fill="both", expand=True)

        self.binds_list = tk.Listbox(
            list_card,
            bg=BG_PREVIEW,
            fg=FG_TEXT,
            selectbackground=ACCENT,
            selectforeground="#FFFFFF",
            relief="flat",
            highlightthickness=0,
            font=("Consolas", 9),
            height=9,
        )
        self.binds_list.pack(fill="both", expand=True)
        self._refresh_binds_list()

        self._section_title(page, "Agregar nuevo bind")
        form_card = CardSection(page, padx=14, pady=12)
        form_card.pack(fill="x")

        form_row = tk.Frame(form_card, bg=BG_CARD)
        form_row.pack(fill="x", pady=(0, 10))

        tk.Label(form_row, text="Tecla", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8)).pack(side="left")
        tk.Entry(
            form_row,
            textvariable=self.bind_key_var,
            width=8,
            bg=BG_CONTROL,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Consolas", 9),
        ).pack(side="left", padx=(6, 12), ipady=5)

        tk.Label(form_row, text="Comando", bg=BG_CARD, fg=FG_MUTED, font=("Segoe UI", 8)).pack(side="left")
        tk.Entry(
            form_row,
            textvariable=self.bind_cmd_var,
            bg=BG_CONTROL,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Consolas", 9),
        ).pack(side="left", fill="x", expand=True, padx=(6, 0), ipady=5)

        btns = tk.Frame(form_card, bg=BG_CARD)
        btns.pack(fill="x")
        add_btn = tk.Button(
            btns,
            text="+ Agregar Bind",
            command=self._add_bind,
            bg=ACCENT,
            fg="#FFFFFF",
            activebackground=ACCENT_HOVER,
            activeforeground="#FFFFFF",
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
        )
        add_btn.pack(side="left")
        self._make_secondary_btn(btns, "Eliminar seleccionado", self._remove_bind).pack(side="right")
        return page

    def _build_steam_page(self, parent: tk.Frame) -> tk.Frame:
        page = tk.Frame(parent, bg=BG_MAIN)
        self._page_header(
            page,
            "Ruta de Steam CFG",
            "Ubicación donde se guardará autoexec.cfg (con respaldo automático).",
        )

        self._section_title(page, "Carpeta destino")
        card = CardSection(page, padx=14, pady=14)
        card.pack(fill="x")

        tk.Label(
            card,
            text="Ruta de left4dead2\\cfg",
            bg=BG_CARD,
            fg=FG_TEXT,
            font=("Segoe UI", 9, "bold"),
        ).pack(anchor="w", pady=(0, 8))

        row = tk.Frame(card, bg=BG_CARD)
        row.pack(fill="x")

        tk.Entry(
            row,
            textvariable=self.cfg_dir_var,
            bg=BG_CONTROL,
            fg=FG_TEXT,
            insertbackground=ACCENT,
            relief="flat",
            font=("Consolas", 9),
        ).pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))

        self._make_secondary_btn(row, "Buscar...", self._browse_cfg_dir).pack(side="right")

        btn_row = tk.Frame(card, bg=BG_CARD, pady=10)
        btn_row.pack(fill="x")
        self._make_secondary_btn(btn_row, "Autodetectar Steam", self._redetect_steam).pack(side="left")
        return page

    def _add_slider_row(
        self,
        card: tk.Frame,
        label: str,
        var: tk.Variable,
        frm: float,
        to: float,
        res: float,
        val_key: str,
        fmt: str = "{}",
        first: bool = False,
    ) -> None:
        if not first:
            tk.Frame(card, bg=DIVIDER, height=1).pack(fill="x", padx=14)
        row = tk.Frame(card, bg=BG_CARD, padx=14, pady=9)
        row.pack(fill="x")

        tk.Label(row, text=label, bg=BG_CARD, fg=FG_TEXT, font=("Segoe UI", 9)).pack(side="left")

        slider = AccentSlider(
            row,
            variable=var,
            from_=frm,
            to=to,
            resolution=res,
            command=lambda k=val_key, v=var, f=fmt: self._handle_slider(k, v, f),
            bg=BG_CARD,
            width=165,
            height=22,
        )
        slider.pack(side="right")

        val_lbl = tk.Label(
            row,
            text=fmt.format(var.get()),
            bg=BG_CARD,
            fg=FG_SECONDARY,
            font=("Consolas", 9),
            width=8,
            anchor="e",
        )
        val_lbl.pack(side="right", padx=(0, 8))
        self.value_labels[val_key] = (val_lbl, fmt)

    def _make_secondary_btn(self, parent: tk.Widget, text: str, command: Callable[[], None]) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=BG_CONTROL,
            fg=FG_TEXT,
            activebackground=BG_CONTROL_HOVER,
            activeforeground=FG_TEXT,
            relief="flat",
            padx=12,
            pady=5,
            cursor="hand2",
            font=("Segoe UI", 9),
        )
        btn.bind("<Enter>", lambda _e: btn.configure(bg=BG_CONTROL_HOVER))
        btn.bind("<Leave>", lambda _e: btn.configure(bg=BG_CONTROL))
        return btn

    # ------------------------------------------------------------------
    # Navigation & Search
    # ------------------------------------------------------------------
    def _show_page(self, key: str) -> None:
        self.active_page = key
        for frame in self.pages.values():
            frame.pack_forget()
        self.pages[key].pack(fill="both", expand=True)
        self._update_nav_highlight(key)

        if key == "preview":
            self.preview_panel.pack_forget()
        elif self.preview_visible:
            self.preview_panel.pack(side="right", fill="y", padx=(14, 0))

    def _apply_search_filter(self) -> None:
        q = self.search_var.get().strip().lower()
        if not q:
            for _label, row in self.glow_rows:
                row.pack(fill="x")
            return

        # Quick jump if user searches a section keyword
        if any(k in q for k in ("rate", "interp", "red", "cmd", "update", "tick")):
            self._show_page("network")
        elif any(k in q for k in ("fov", "gamma", "mira", "crosshair", "net_graph", "camara", "cámara")):
            self._show_page("camera")
        elif any(k in q for k in ("bind", "tecla")):
            self._show_page("binds")
        elif any(k in q for k in ("steam", "ruta", "carpeta", "cfg")):
            self._show_page("steam")
        else:
            # Filter glow rows when on glows
            matched = False
            for label, row in self.glow_rows:
                if q in label:
                    row.pack(fill="x")
                    matched = True
                else:
                    row.pack_forget()
            if matched:
                self._show_page("glows")

    # ------------------------------------------------------------------
    # Actions & Callbacks
    # ------------------------------------------------------------------
    def _handle_slider(self, key: str, var: tk.Variable, fmt: str) -> None:
        if key in self.value_labels:
            lbl, _f = self.value_labels[key]
            lbl.configure(text=fmt.format(var.get()))
        self._on_ui_change()

    def _set_status(self, text: str, accent: bool = False) -> None:
        self.status_lbl.configure(text=text, fg=ACCENT if accent else FG_MUTED)

    def _pick_glow_color(self, prefix: str) -> None:
        chosen = colorchooser.askcolor(color=self.cfg.glows.get(prefix, "#FFFFFF"), title="Color de contorno")
        if chosen and chosen[1]:
            hex_col = chosen[1].upper()
            self.cfg.glows[prefix] = hex_col
            btn = self.glow_buttons.get(prefix)
            if btn:
                btn.configure(bg=hex_col, text=hex_col, fg=_contrast_fg(hex_col))
            self._refresh_preview()
            self._set_status(f"Actualizado {prefix} → {hex_col}")

    def _reset_glows(self) -> None:
        for prefix, _, default_hex in GLOW_DEFINITIONS:
            self.cfg.glows[prefix] = default_hex
            if prefix in self.glow_buttons:
                self.glow_buttons[prefix].configure(bg=default_hex, text=default_hex, fg=_contrast_fg(default_hex))
        self._refresh_preview()
        self._set_status("Colores restaurados")

    def _pick_crosshair_color(self) -> None:
        chosen = colorchooser.askcolor(color=self.cfg.crosshair_color, title="Color de mira L4D2")
        if chosen and chosen[1]:
            col = chosen[1].upper()
            self.cfg.crosshair_color = col
            if self.ch_color_btn:
                self.ch_color_btn.configure(bg=col, text=col, fg=_contrast_fg(col))
            self._refresh_preview()

    def _apply_network_preset(self, name: str) -> None:
        vals = NETWORK_PRESETS[name]
        self.cmdrate_var.set(int(vals["cl_cmdrate"]))
        self.updaterate_var.set(int(vals["cl_updaterate"]))
        self.interp_var.set(float(vals["cl_interp"]))
        self.interp_ratio_var.set(int(vals["cl_interp_ratio"]))
        self.rate_var.set(int(vals["rate"]))

        for p_name, btn in self.preset_buttons.items():
            if p_name == name:
                btn.configure(bg=ACCENT, fg="#FFFFFF")
            else:
                btn.configure(bg=BG_CONTROL, fg=FG_TEXT)
        self.active_preset = name
        self._sync_value_labels()
        self._on_ui_change()
        self._set_status(f"Preset aplicado: {name}", accent=True)

    def _refresh_binds_list(self) -> None:
        self.binds_list.delete(0, tk.END)
        for b in self.cfg.binds:
            self.binds_list.insert(tk.END, f'  bind "{b["key"]}"  "{b["command"]}"')

    def _add_bind(self) -> None:
        key = self.bind_key_var.get().strip()
        cmd = self.bind_cmd_var.get().strip()
        if not key or not cmd:
            messagebox.showwarning("Datos incompletos", "Escribe la tecla y el comando.")
            return
        self.cfg.binds.append({"key": key, "command": cmd, "desc": ""})
        self.bind_key_var.set("")
        self.bind_cmd_var.set("")
        self._refresh_binds_list()
        self._refresh_preview()
        self._set_status(f'Bind agregado: "{key}"')

    def _remove_bind(self) -> None:
        sel = self.binds_list.curselection()
        if not sel:
            return
        self.cfg.binds.pop(sel[0])
        self._refresh_binds_list()
        self._refresh_preview()
        self._set_status("Bind eliminado")

    def _on_ui_change(self) -> None:
        self.cfg.cl_cmdrate = int(self.cmdrate_var.get())
        self.cfg.cl_updaterate = int(self.updaterate_var.get())
        self.cfg.cl_interp = round(float(self.interp_var.get()), 4)
        self.cfg.cl_interp_ratio = int(self.interp_ratio_var.get())
        self.cfg.rate = int(self.rate_var.get())

        self.cfg.cl_viewmodelfovsurvivor = int(self.fov_var.get())
        self.cfg.mat_monitorgamma = round(float(self.gamma_var.get()), 2)
        self.cfg.net_graph = int(self.netgraph_var.get())
        self.cfg.cl_crosshair_alpha = int(self.ch_alpha_var.get())
        self.cfg.cl_crosshair_thickness = int(self.ch_thick_var.get())
        self.cfg.cl_crosshair_dynamic = 1 if self.ch_dyn_var.get() else 0

        self._refresh_preview()

    def _sync_value_labels(self) -> None:
        mapping = {
            "cmdrate": self.cmdrate_var,
            "updaterate": self.updaterate_var,
            "interp": self.interp_var,
            "interp_ratio": self.interp_ratio_var,
            "rate": self.rate_var,
            "fov": self.fov_var,
            "gamma": self.gamma_var,
            "netgraph": self.netgraph_var,
            "ch_alpha": self.ch_alpha_var,
            "ch_thick": self.ch_thick_var,
        }
        for key, var in mapping.items():
            if key in self.value_labels:
                lbl, fmt = self.value_labels[key]
                lbl.configure(text=fmt.format(var.get()))

    def _sync_vars_to_ui(self) -> None:
        self.cmdrate_var.set(self.cfg.cl_cmdrate)
        self.updaterate_var.set(self.cfg.cl_updaterate)
        self.interp_var.set(self.cfg.cl_interp)
        self.interp_ratio_var.set(self.cfg.cl_interp_ratio)
        self.rate_var.set(self.cfg.rate)

        self.fov_var.set(self.cfg.cl_viewmodelfovsurvivor)
        self.gamma_var.set(self.cfg.mat_monitorgamma)
        self.netgraph_var.set(self.cfg.net_graph)
        self.ch_alpha_var.set(self.cfg.cl_crosshair_alpha)
        self.ch_thick_var.set(self.cfg.cl_crosshair_thickness)
        self.ch_dyn_var.set(bool(self.cfg.cl_crosshair_dynamic))
        self._sync_value_labels()

        for prefix, _, default_hex in GLOW_DEFINITIONS:
            col = self.cfg.glows.get(prefix, default_hex)
            if prefix in self.glow_buttons:
                self.glow_buttons[prefix].configure(bg=col, text=col, fg=_contrast_fg(col))
        if self.ch_color_btn:
            col = self.cfg.crosshair_color
            self.ch_color_btn.configure(bg=col, text=col, fg=_contrast_fg(col))
        self._refresh_binds_list()

    def _write_highlighted_code(self, widget: tk.Text, text: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", tk.END)
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("//"):
                widget.insert(tk.END, line + "\n", "comment")
            elif stripped.startswith("bind "):
                widget.insert(tk.END, "bind ", "accent")
                widget.insert(tk.END, line[5:] + "\n", "val")
            elif " " in stripped:
                parts = line.split(" ", 1)
                widget.insert(tk.END, parts[0] + " ", "cmd")
                widget.insert(tk.END, parts[1] + "\n", "val")
            else:
                widget.insert(tk.END, line + "\n")
        widget.configure(state="disabled")

    def _refresh_preview(self) -> None:
        text = generate_autoexec_text(self.cfg)
        self._write_highlighted_code(self.preview_text, text)
        self._write_highlighted_code(self.full_preview_text, text)

    def _browse_cfg_dir(self) -> None:
        folder = filedialog.askdirectory(title="Selecciona la carpeta left4dead2\\cfg")
        if folder:
            self.cfg_dir_var.set(os.path.normpath(folder))
            self._set_status("Carpeta cfg actualizada")

    def _redetect_steam(self) -> None:
        found = find_l4d2_cfg_dir()
        if found:
            self.cfg_dir_var.set(found)
            self._set_status("Steam autodetectado", accent=True)
        else:
            messagebox.showinfo("No encontrado", "No se pudo detectar automáticamente la carpeta de L4D2.")

    def _save_to_l4d2(self) -> None:
        cfg_dir = self.cfg_dir_var.get().strip()
        if not cfg_dir:
            messagebox.showwarning("Ruta requerida", "Selecciona la carpeta left4dead2\\cfg primero.")
            self._show_page("steam")
            return
        try:
            backup = save_autoexec_file(cfg_dir, self.cfg)
        except Exception as exc:
            messagebox.showerror("Error al guardar", str(exc))
            return

        msg = f"Se guardó correctamente en:\n{os.path.join(cfg_dir, 'autoexec.cfg')}"
        if backup:
            msg += f"\n\nSe creó respaldo del anterior en:\n{backup}"
        self._set_status("autoexec.cfg guardado", accent=True)
        messagebox.showinfo("Listo", msg)

    def _export_json(self) -> None:
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("Perfil JSON", "*.json")],
            title="Exportar perfil",
        )
        if path:
            export_profile_json(path, self.cfg)
            self._set_status("Perfil JSON exportado", accent=True)
            messagebox.showinfo("Exportado", "Perfil exportado correctamente.")

    def _import_json(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[("Perfil JSON", "*.json")],
            title="Importar perfil",
        )
        if not path:
            return
        try:
            self.cfg = import_profile_json(path)
            self._sync_vars_to_ui()
            self._refresh_preview()
            self._set_status("Perfil JSON importado", accent=True)
        except Exception as exc:
            messagebox.showerror("Error al importar", str(exc))


def main() -> None:
    root = tk.Tk()
    L4D2AutoexecApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
