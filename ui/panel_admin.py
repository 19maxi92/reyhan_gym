"""
Panel de Administración — Monitor de la notebook.
Secciones: Dashboard · Socios · Pagos · Planes · Puerta · Backup
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
from datetime import date, datetime

try:
    from PIL import Image, ImageTk
    PIL_OK = True
except ImportError:
    PIL_OK = False

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import db.database as db
from core.puerta import puerta, listar_dispositivos_hid, guardar_config
from ui.ventana_acceso import ultimo_acceso

# ─── TEMAS ─────────────────────────────────────────────────────────────────────
TEMAS = {
    "dark": {
        "BG":            "#1a1a1a",
        "SIDEBAR_BG":    "#2e2e2e",
        "CARD_BG":       "#252525",
        "ENTRADA_BG":    "#2a2a2a",
        "ACENTO":        "#f4812e",
        "TEXT":          "#f5f5f5",
        "TEXT_DIM":      "#aaaaaa",
        "SEP":           "#2a2a2a",
        "TREE_BG":       "#1e1e1e",
        "TREE_HEAD":     "#0d0d0d",
        "SIDEBAR_ACT":   "#3a3a3a",
        "BTN_CANCEL":    "#333333",
        "BTN_CANCEL_FG": "#f5f5f5",
    },
    "claro": {
        "BG":            "#f5f5f5",
        "SIDEBAR_BG":    "#e8e8e8",
        "CARD_BG":       "#ffffff",
        "ENTRADA_BG":    "#ffffff",
        "ACENTO":        "#d96818",
        "TEXT":          "#1a1a1a",
        "TEXT_DIM":      "#555555",
        "SEP":           "#cccccc",
        "TREE_BG":       "#ffffff",
        "TREE_HEAD":     "#d0d0d0",
        "SIDEBAR_ACT":   "#cccccc",
        "BTN_CANCEL":    "#cccccc",
        "BTN_CANCEL_FG": "#1a1a1a",
    },
}

OK    = "#2ecc71"
ERROR = "#e74c3c"
WARN  = "#f39c12"

FONT_TITULO  = ("Georgia", 18, "bold")
FONT_LABEL   = ("Segoe UI", 10)
FONT_BOLD    = ("Segoe UI", 10, "bold")
FONT_SMALL   = ("Segoe UI", 9)
FONT_SIDEBAR = ("Segoe UI", 11)

_tema = {"actual": "dark"}


def T(key):
    return TEMAS[_tema["actual"]][key]


def entrada(parent, textvariable=None, width=30, **kw):
    return tk.Entry(
        parent, textvariable=textvariable, width=width,
        bg=T("ENTRADA_BG"), fg=T("TEXT"), insertbackground=T("TEXT"),
        selectbackground=T("ACENTO"), selectforeground="#ffffff",
        relief="flat", font=FONT_LABEL,
        highlightthickness=1,
        highlightbackground=T("SEP"),
        highlightcolor=T("ACENTO"), **kw
    )


def boton(parent, text, command, color=None, fg=None, **kw):
    c  = color or T("ACENTO")
    fg = fg or "#ffffff"
    return tk.Button(
        parent, text=text, command=command,
        bg=c, fg=fg, font=FONT_BOLD,
        relief="flat", cursor="hand2",
        activebackground=c, activeforeground=fg,
        padx=12, pady=6, **kw
    )


# ══════════════════════════════════════════════════════════════════════════════
class PanelAdmin(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=T("BG"))
        self.pack(fill="both", expand=True)
        self._seccion_actual = None
        self._build()
        self.mostrar_dashboard()

    # ─── SIDEBAR ──────────────────────────────────────────────────────────────
    def _build(self):
        self.sidebar = tk.Frame(self, bg=T("SIDEBAR_BG"), width=200)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo sidebar
        icon_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "icon")
        logo_path = None
        for _name in ("logo_sidebar.jpeg", "logo_sidebar.jpg", "logo_sidebar.png"):
            _p = os.path.join(icon_dir, _name)
            if os.path.exists(_p):
                logo_path = _p
                break
        self._sidebar_img = None
        if PIL_OK and logo_path and os.path.exists(logo_path):
            try:
                pil_img = Image.open(logo_path).convert("RGBA")
                ratio = min(188 / pil_img.width, 110 / pil_img.height)
                nw, nh = int(pil_img.width * ratio), int(pil_img.height * ratio)
                pil_img = pil_img.resize((nw, nh), Image.LANCZOS)
                self._sidebar_img = ImageTk.PhotoImage(pil_img)
            except Exception:
                self._sidebar_img = None

        if self._sidebar_img:
            self.lbl_gym = tk.Label(self.sidebar, image=self._sidebar_img,
                                    bg=T("SIDEBAR_BG"))
            self.lbl_gym.pack(pady=(16, 10))
            self.lbl_sub = None
        else:
            self.lbl_gym = tk.Label(
                self.sidebar, text="REYHAN", font=("Georgia", 22, "bold"),
                fg=T("ACENTO"), bg=T("SIDEBAR_BG")
            )
            self.lbl_gym.pack(pady=(24, 2))
            self.lbl_sub = tk.Label(
                self.sidebar, text="Centro de Entrenamiento",
                font=FONT_SMALL, fg=T("TEXT_DIM"), bg=T("SIDEBAR_BG")
            )
            self.lbl_sub.pack(pady=(0, 12))

        self.sep_top = tk.Frame(self.sidebar, bg=T("SEP"), height=1)
        self.sep_top.pack(fill="x", padx=16, pady=(0, 8))

        # Botones de navegación
        self._btns_sidebar = {}
        secciones = [
            ("📊 Dashboard",  self.mostrar_dashboard),
            ("👥 Socios",     self.mostrar_socios),
            ("💰 Pagos",      self.mostrar_pagos),
            ("📋 Planes",     self.mostrar_planes),
            ("🚪 Puerta",     self.mostrar_puerta),
            ("💾 Backup",     self.hacer_backup),
        ]
        for nombre, cmd in secciones:
            b = tk.Button(
                self.sidebar, text=nombre, command=cmd,
                bg=T("SIDEBAR_BG"), fg=T("TEXT"),
                font=FONT_SIDEBAR, relief="flat",
                anchor="w", padx=20, pady=10,
                activebackground=T("SIDEBAR_ACT"),
                activeforeground=T("ACENTO"),
                cursor="hand2"
            )
            b.pack(fill="x")
            self._btns_sidebar[nombre] = b

        # Separador inferior + toggle tema al fondo del sidebar
        self.sep_bot = tk.Frame(self.sidebar, bg=T("SEP"), height=1)
        self.sep_bot.pack(side="bottom", fill="x", padx=16, pady=4)

        self.btn_tema = tk.Button(
            self.sidebar, text="☀  Modo Claro",
            command=self._toggle_tema,
            bg=T("SIDEBAR_BG"), fg=T("TEXT_DIM"),
            font=("Segoe UI", 9), relief="flat",
            cursor="hand2", pady=8,
            activebackground=T("SIDEBAR_ACT"),
            activeforeground=T("ACENTO")
        )
        self.btn_tema.pack(side="bottom", fill="x")

        self.btn_monitor = tk.Button(
            self.sidebar, text="📺  Activar Monitor",
            command=self._activar_monitor,
            bg=T("ACENTO"), fg="#ffffff",
            font=("Segoe UI", 10, "bold"), relief="flat",
            cursor="hand2", pady=10,
            activebackground=T("ACENTO"), activeforeground="#ffffff"
        )
        self.btn_monitor.pack(side="bottom", fill="x")

        # Panel derecho (header fijo + contenido variable)
        self.right_panel = tk.Frame(self, bg=T("BG"))
        self.right_panel.pack(side="left", fill="both", expand=True)

        # Header bar persistente — último acceso siempre visible
        self.header_bar = tk.Frame(self.right_panel, bg=T("CARD_BG"), height=32)
        self.header_bar.pack(fill="x", side="top")
        self.header_bar.pack_propagate(False)
        self.lbl_hdr_ua = tk.Label(
            self.header_bar, text="🖥  Sin actividad",
            font=FONT_SMALL, fg=T("TEXT_DIM"), bg=T("CARD_BG")
        )
        self.lbl_hdr_ua.pack(side="right", padx=16)

        self.contenido = tk.Frame(self.right_panel, bg=T("BG"))
        self.contenido.pack(fill="both", expand=True)

        self._ua_poll_id = None
        self._poll_acceso_global()

    # ─── TEMA ─────────────────────────────────────────────────────────────────
    def _toggle_tema(self):
        _tema["actual"] = "claro" if _tema["actual"] == "dark" else "dark"
        self._aplicar_tema()
        if self._seccion_actual:
            self._seccion_actual()
        else:
            self.mostrar_dashboard()

    def _poll_acceso_global(self):
        import time as _t
        tipo = ultimo_acceso.get("tipo")
        ts   = ultimo_acceso.get("ts", 0)
        if tipo and ts:
            hace = int(_t.time() - ts)
            hace_txt = f"{hace}s" if hace < 60 else (f"{hace//60}min" if hace < 3600 else f"{hace//3600}h")
            icono = "✅" if tipo == "ok" else ("❌" if tipo == "vencida" else "⚠️")
            nombre = ultimo_acceso.get("nombre") or ultimo_acceso.get("dni", "")
            color  = OK if tipo == "ok" else (ERROR if tipo == "vencida" else WARN)
            txt    = f"🖥  {icono} {nombre} — hace {hace_txt}"
        else:
            txt, color = "🖥  Sin actividad", T("TEXT_DIM")
        try:
            self.lbl_hdr_ua.config(text=txt, fg=color, bg=T("CARD_BG"))
            self.header_bar.config(bg=T("CARD_BG"))
        except Exception:
            return
        self._ua_poll_id = self.after(2000, self._poll_acceso_global)

    def _aplicar_tema(self):
        self.configure(bg=T("BG"))
        self.sidebar.configure(bg=T("SIDEBAR_BG"))
        self.right_panel.configure(bg=T("BG"))
        self.header_bar.configure(bg=T("CARD_BG"))
        self.lbl_hdr_ua.configure(bg=T("CARD_BG"))
        self.contenido.configure(bg=T("BG"))
        self.lbl_gym.configure(bg=T("SIDEBAR_BG"))
        if self.lbl_sub:
            self.lbl_sub.configure(fg=T("TEXT_DIM"), bg=T("SIDEBAR_BG"))
        self.sep_top.configure(bg=T("SEP"))
        self.sep_bot.configure(bg=T("SEP"))
        icono = "🌙  Modo Oscuro" if _tema["actual"] == "claro" else "☀  Modo Claro"
        self.btn_tema.configure(
            text=icono, bg=T("SIDEBAR_BG"), fg=T("TEXT_DIM"),
            activebackground=T("SIDEBAR_ACT"), activeforeground=T("ACENTO")
        )
        for b in self._btns_sidebar.values():
            b.configure(
                bg=T("SIDEBAR_BG"), fg=T("TEXT"),
                activebackground=T("SIDEBAR_ACT"), activeforeground=T("ACENTO")
            )
        self.btn_monitor.configure(bg=T("ACENTO"), activebackground=T("ACENTO"))
        try:
            self.winfo_toplevel().configure(bg=T("BG"))
        except Exception:
            pass

    # ─── HELPERS ──────────────────────────────────────────────────────────────
    def _limpiar(self):
        if hasattr(self, "_poll_id") and self._poll_id:
            try:
                self.contenido.after_cancel(self._poll_id)
            except Exception:
                pass
            self._poll_id = None
        for w in self.contenido.winfo_children():
            w.destroy()

    def _titulo(self, texto):
        tk.Label(
            self.contenido, text=texto, font=FONT_TITULO,
            fg=T("ACENTO"), bg=T("BG")
        ).pack(anchor="w", padx=24, pady=(20, 4))
        tk.Frame(self.contenido, bg=T("ACENTO"), height=2).pack(
            fill="x", padx=24, pady=(0, 16)
        )

    def _tabla(self, parent, cols):
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Gym.Treeview",
            background=T("TREE_BG"), foreground=T("TEXT"),
            rowheight=28, fieldbackground=T("TREE_BG"),
            borderwidth=0, font=FONT_SMALL)
        style.configure("Gym.Treeview.Heading",
            background=T("TREE_HEAD"), foreground=T("ACENTO"),
            font=FONT_BOLD, relief="flat")
        style.map("Gym.Treeview", background=[("selected", T("ENTRADA_BG"))])

        frame = tk.Frame(parent, bg=T("BG"))
        tree  = ttk.Treeview(frame, columns=cols, show="headings",
                              style="Gym.Treeview", height=14)
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=120, anchor="w")
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return frame, tree

    # ══════════════════════════════════════════════════════════════════════════
    # DASHBOARD
    # ══════════════════════════════════════════════════════════════════════════
    def mostrar_dashboard(self):
        self._seccion_actual = self.mostrar_dashboard
        self._limpiar()
        self._titulo("📊 Dashboard")
        data = db.get_dashboard()

        frame_cards = tk.Frame(self.contenido, bg=T("BG"))
        frame_cards.pack(fill="x", padx=24, pady=8)
        cards = [
            ("Socios Activos",      str(data["total_activos"]),          T("ACENTO")),
            ("Cuotas Vencidas",     str(data["vencidos"]),                ERROR),
            ("Vencen en 7 días",    str(len(data["proximos_a_vencer"])), WARN),
            ("Cumpleaños este mes", str(len(data["cumples_mes"])),         OK),
        ]
        for titulo, valor, color in cards:
            c = tk.Frame(frame_cards, bg=T("CARD_BG"), padx=20, pady=16)
            c.pack(side="left", padx=8, ipadx=10)
            tk.Label(c, text=valor, font=("Georgia", 32, "bold"),
                     fg=color, bg=T("CARD_BG")).pack()
            tk.Label(c, text=titulo, font=FONT_SMALL,
                     fg=T("TEXT_DIM"), bg=T("CARD_BG")).pack()

        # Card último acceso — derecha del dashboard
        ua_card = tk.Frame(frame_cards, bg=T("CARD_BG"), padx=20, pady=12)
        ua_card.pack(side="right", padx=8, ipadx=10, fill="y")
        tk.Label(ua_card, text="🖥  Último acceso",
                 font=FONT_SMALL, fg=T("TEXT_DIM"), bg=T("CARD_BG")).pack(anchor="w")
        self._lbl_dash_ua_estado = tk.Label(ua_card, text="— Sin actividad —",
                                            font=FONT_BOLD, fg=T("TEXT_DIM"), bg=T("CARD_BG"))
        self._lbl_dash_ua_estado.pack(anchor="w", pady=(6, 2))
        self._lbl_dash_ua_nombre = tk.Label(ua_card, text="",
                                            font=FONT_LABEL, fg=T("TEXT"), bg=T("CARD_BG"))
        self._lbl_dash_ua_nombre.pack(anchor="w")
        self._lbl_dash_ua_hace = tk.Label(ua_card, text="",
                                          font=FONT_SMALL, fg=T("TEXT_DIM"), bg=T("CARD_BG"))
        self._lbl_dash_ua_hace.pack(anchor="w")
        self._poll_id = None
        self._poll_acceso_dashboard()

        # Próximos a vencer
        fp = tk.Frame(self.contenido, bg=T("BG"))
        fp.pack(fill="both", expand=True, padx=24, pady=8)
        tk.Label(fp, text="⏰ Vencen próximamente",
                 font=FONT_BOLD, fg=WARN, bg=T("BG")).pack(anchor="w", pady=(8, 4))
        if data["proximos_a_vencer"]:
            ft, tree = self._tabla(fp, ("Apellido", "Nombre", "Celular", "Vence"))
            for s in data["proximos_a_vencer"]:
                tree.insert("", "end", values=(
                    s["apellido"], s["nombre"],
                    s["celular"] or "-", s["fecha_vencimiento"]
                ))
            ft.pack(fill="x", pady=4)
        else:
            tk.Label(fp, text="No hay socios próximos a vencer.",
                     fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w")

        # Cumpleaños
        fc = tk.Frame(self.contenido, bg=T("BG"))
        fc.pack(fill="x", padx=24, pady=8)
        tk.Label(fc, text="🎂 Cumpleaños del mes",
                 font=FONT_BOLD, fg=OK, bg=T("BG")).pack(anchor="w", pady=(8, 4))
        if data["cumples_mes"]:
            for s in data["cumples_mes"]:
                dia = s["fecha_nacimiento"][8:10] if s["fecha_nacimiento"] else "?"
                tk.Label(fc,
                    text=f"  {dia} — {s['apellido']}, {s['nombre']}  📱 {s['celular'] or '-'}",
                    fg=T("TEXT"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w")
        else:
            tk.Label(fc, text="No hay cumpleaños este mes.",
                     fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w")


    def _poll_acceso_dashboard(self):
        import time as _t
        tipo = ultimo_acceso.get("tipo")
        ts   = ultimo_acceso.get("ts", 0)
        if tipo and ts:
            hace = int(_t.time() - ts)
            hace_txt = f"hace {hace}s" if hace < 60 else (f"hace {hace//60}min" if hace < 3600 else f"hace {hace//3600}h")
            if tipo == "ok":
                estado_txt, color = "✅  Acceso habilitado", OK
            elif tipo == "vencida":
                estado_txt, color = "❌  Cuota vencida", ERROR
            else:
                estado_txt, color = "⚠️  DNI no registrado", WARN
            nombre = ultimo_acceso.get("nombre") or ultimo_acceso.get("dni", "")
            try:
                self._lbl_dash_ua_estado.config(text=estado_txt, fg=color)
                self._lbl_dash_ua_nombre.config(text=nombre)
                self._lbl_dash_ua_hace.config(text=hace_txt)
            except Exception:
                return
        self._poll_id = self.contenido.after(2000, self._poll_acceso_dashboard)

    # ══════════════════════════════════════════════════════════════════════════
    # SOCIOS
    # ══════════════════════════════════════════════════════════════════════════
    def mostrar_socios(self):
        self._seccion_actual = self.mostrar_socios
        self._limpiar()
        self._titulo("👥 Socios")

        bar = tk.Frame(self.contenido, bg=T("BG"))
        bar.pack(fill="x", padx=24, pady=4)
        self.var_buscar = tk.StringVar()
        self.var_buscar.trace("w", lambda *a: self._actualizar_lista())
        entrada(bar, textvariable=self.var_buscar, width=36).pack(side="left", ipady=4)
        tk.Label(bar, text="  🔍 Nombre, DNI, celular, nota...",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(side="left")
        boton(bar, "+ Nuevo Socio", self._form_nuevo_socio).pack(side="right")
        boton(bar, "⬇ Exportar CSV", self._exportar_csv,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right", padx=4)
        boton(bar, "📝 Notas", self._editar_nota_seleccionado,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right", padx=4)

        cols = ("DNI", "Apellido", "Nombre", "Celular", "Plan", "Estado", "Vence", "Alta", "📝 Notas")
        ft, self.tree_socios = self._tabla(self.contenido, cols)
        self.tree_socios.column("DNI",      width=85,  anchor="w")
        self.tree_socios.column("Apellido", width=120, anchor="w")
        self.tree_socios.column("Nombre",   width=110, anchor="w")
        self.tree_socios.column("Celular",  width=100, anchor="w")
        self.tree_socios.column("Plan",     width=155, anchor="w")
        self.tree_socios.column("Estado",   width=85,  anchor="center")
        self.tree_socios.column("Vence",    width=88,  anchor="center")
        self.tree_socios.column("Alta",     width=88,  anchor="center")
        self.tree_socios.column("📝 Notas", width=220, anchor="w")
        self.tree_socios.tag_configure("con_nota", foreground=WARN)
        ft.pack(fill="both", expand=True, padx=24, pady=8)
        self.tree_socios.bind("<Double-1>", self._on_doble_click_socio)
        tk.Label(self.contenido,
                 text="Doble click para editar  ·  Doble click en la columna 📝 Notas (o botón 📝 Notas) para anotar",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(pady=4)
        self._actualizar_lista()

    def _actualizar_lista(self):
        texto  = self.var_buscar.get() if hasattr(self, "var_buscar") else ""
        socios = db.buscar_socios(texto)
        self.tree_socios.delete(*self.tree_socios.get_children())
        for s in socios:
            vigente = db.cuota_vigente(s["id"])
            pagos   = db.get_pagos_socio(s["id"])
            vence   = pagos[0]["fecha_vencimiento"] if pagos else "-"
            self.tree_socios.insert("", "end", iid=s["id"], values=(
                s["dni"], s["apellido"], s["nombre"],
                s["celular"] or "-", s["plan_nombre"] or "-",
                "✅ Al día" if vigente else "❌ Vencida",
                vence, s.get("fecha_alta", "-") or "-",
                self._nota_corta(s)
            ), tags=("con_nota",) if s.get("observaciones") else ())

    @staticmethod
    def _nota_corta(socio):
        """Nota en una sola línea para la tabla (vacía si no hay).
        👁 = la ve el socio en la pantalla del DNI · 🔒 = solo la ve el gym."""
        nota = socio.get("observaciones")
        if not nota:
            return ""
        icono = "👁" if socio.get("nota_visible", 1) else "🔒"
        return f"{icono} " + " / ".join(l.strip() for l in nota.splitlines() if l.strip())

    def _on_doble_click_socio(self, event):
        fila = self.tree_socios.identify_row(event.y)
        if not fila:
            return
        self.tree_socios.selection_set(fila)
        # Columna de notas = la última → abre el editor rápido de notas
        col = self.tree_socios.identify_column(event.x)
        if col == f"#{len(self.tree_socios['columns'])}":
            self._editar_nota(int(fila))
        else:
            self._abrir_socio()

    def _editar_nota_seleccionado(self):
        sel = self.tree_socios.selection()
        if not sel:
            messagebox.showinfo("Notas", "Seleccioná un socio de la lista primero.", parent=self)
            return
        self._editar_nota(int(sel[0]))

    def _editar_nota(self, socio_id):
        """Ventanita para anotar cosas cortas del socio (ej: "Debe $2500")."""
        socio = db.get_socio_por_id(socio_id)
        if not socio:
            return
        win = tk.Toplevel(self)
        win.title(f"Notas — {socio['apellido']}, {socio['nombre']}")
        win.configure(bg=T("BG"))
        win.resizable(False, False)
        win.grab_set()

        tk.Label(win, text=f"📝 {socio['apellido']}, {socio['nombre']}",
                 font=FONT_BOLD, fg=T("ACENTO"), bg=T("BG")).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(win, text='Anotaciones cortas, ej: "Debe $2500", "Se le deben $5000"',
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=16)
        var_visible = tk.BooleanVar(value=bool(socio.get("nota_visible", 1)))

        txt = tk.Text(win, width=44, height=4, wrap="word",
                      bg=T("ENTRADA_BG"), fg=T("TEXT"), insertbackground=T("TEXT"),
                      selectbackground=T("ACENTO"), selectforeground="#ffffff",
                      relief="flat", font=FONT_LABEL, highlightthickness=1,
                      highlightbackground=T("SEP"), highlightcolor=T("ACENTO"))
        txt.pack(padx=16, pady=8)
        txt.insert("1.0", socio.get("observaciones") or "")
        txt.focus_set()
        tk.Checkbutton(win, text="👁  Que el socio la vea al poner su DNI (pantalla de la puerta)",
                       variable=var_visible,
                       bg=T("BG"), fg=T("TEXT"), selectcolor=T("ENTRADA_BG"),
                       activebackground=T("BG"), activeforeground=T("TEXT"),
                       font=FONT_SMALL).pack(anchor="w", padx=12, pady=(0, 8))

        def guardar(event=None):
            db.set_observaciones(socio_id, txt.get("1.0", "end"), var_visible.get())
            win.destroy()
            self._refrescar_listas()
            return "break"

        def borrar():
            if messagebox.askyesno("Borrar nota", "¿Borrar la nota de este socio?", parent=win):
                db.set_observaciones(socio_id, "")
                win.destroy()
                self._refrescar_listas()

        txt.bind("<Control-Return>", guardar)
        fb = tk.Frame(win, bg=T("BG"))
        fb.pack(fill="x", padx=16, pady=(0, 14))
        boton(fb, "💾 Guardar", guardar).pack(side="left")
        if socio.get("observaciones"):
            boton(fb, "🗑 Borrar nota", borrar, color=ERROR, fg="white").pack(side="left", padx=6)
        boton(fb, "Cancelar", win.destroy,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right")

    def _refrescar_listas(self):
        """Refresca la tabla visible (Socios o Pagos) después de editar una nota."""
        for tree, refrescar in (("tree_socios", self._actualizar_lista),
                                ("tree_pagos",  self._actualizar_lista_pagos)):
            try:
                if hasattr(self, tree) and getattr(self, tree).winfo_exists():
                    refrescar()
            except tk.TclError:
                pass

    def _abrir_socio(self):
        sel = self.tree_socios.selection()
        if not sel:
            return
        socio = db.get_socio_por_id(int(sel[0]))
        if socio:
            self._form_socio(socio)

    def _form_nuevo_socio(self):
        self._form_socio(None)

    def _form_socio(self, socio=None):
        win = tk.Toplevel(self)
        win.title("Nuevo Socio" if not socio
                  else f"Editar — {socio['apellido']}, {socio['nombre']}")
        win.configure(bg=T("BG"))
        win.resizable(False, False)
        win.grab_set()

        # Si el socio tiene un plan desactivado se suma a la lista, para no cambiárselo al guardar
        plan_actual  = socio.get("plan_id") if socio else None
        planes       = [p for p in db.get_planes(solo_activos=False)
                        if p["activo"] or p["id"] == plan_actual]
        plan_nombres = [f"{p['nombre']}  (${p['precio']:.0f})" + ("" if p["activo"] else "  — inactivo")
                        for p in planes]
        plan_ids     = [p["id"] for p in planes]
        campos       = {}

        def fila(label, key, valor="", obligatorio=False):
            f = tk.Frame(win, bg=T("BG"))
            f.pack(fill="x", padx=20, pady=3)
            tk.Label(f, text=label + (" *" if obligatorio else ""),
                     fg=T("TEXT") if obligatorio else T("TEXT_DIM"),
                     bg=T("BG"), font=FONT_SMALL, width=18, anchor="w").pack(side="left")
            v = tk.StringVar(value=valor or "")
            entrada(f, textvariable=v, width=32).pack(side="left", ipady=3)
            campos[key] = v

        tk.Label(win, text="Datos del Socio", font=FONT_TITULO,
                 fg=T("ACENTO"), bg=T("BG")).pack(pady=(16, 8))

        fila("DNI",           "dni",              socio["dni"]                      if socio else "", True)
        fila("Nombre",        "nombre",           socio["nombre"]                   if socio else "", True)
        fila("Apellido",      "apellido",         socio["apellido"]                 if socio else "", True)
        fila("Celular",       "celular",          socio["celular"]                  if socio else "", True)
        fila("Fecha Nac.",    "fecha_nacimiento", socio.get("fecha_nacimiento", "") if socio else "")
        fila("Email",         "email",            socio.get("email", "")            if socio else "")
        fila("Notas",         "observaciones",    socio.get("observaciones", "")    if socio else "")

        fp = tk.Frame(win, bg=T("BG"))
        fp.pack(fill="x", padx=20, pady=3)
        fp.columnconfigure(1, weight=1)
        tk.Label(fp, text="Plan *", fg=T("TEXT"), bg=T("BG"),
                 font=FONT_SMALL, anchor="w", width=16).grid(row=0, column=0, sticky="w", padx=(0,10))
        var_plan = tk.StringVar()
        win._var_plan = var_plan  # sin esta referencia Python la descarta y el combo queda vacío
        combo = ttk.Combobox(fp, textvariable=var_plan,
                             values=plan_nombres, state="readonly", width=30)
        if socio:
            # Si el plan ya no existe queda vacío y se pide elegir uno
            if plan_actual in plan_ids:
                combo.current(plan_ids.index(plan_actual))
        elif plan_nombres:
            combo.current(0)
        combo.grid(row=0, column=1, sticky="ew")

        # Checkbox pago inmediato — solo visible al crear nuevo socio
        var_pago_ya = tk.BooleanVar(value=True)
        var_fecha_pago = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        if not socio:
            fc = tk.Frame(win, bg=T("BG"))
            fc.pack(fill="x", padx=20, pady=(8, 2))
            tk.Checkbutton(fc, text="✅ Registrar pago del mes actual",
                           variable=var_pago_ya,
                           bg=T("BG"), fg=T("TEXT"), selectcolor=T("ENTRADA_BG"),
                           activebackground=T("BG"), activeforeground=T("TEXT"),
                           font=FONT_SMALL).pack(side="left")
            tk.Label(fc, text="  Fecha pago:", fg=T("TEXT_DIM"), bg=T("BG"),
                     font=FONT_SMALL).pack(side="left")
            ent_fp = entrada(fc, textvariable=var_fecha_pago, width=12)
            ent_fp.pack(side="left", ipady=2)
            ent_fp.bind("<FocusIn>", lambda e: ent_fp.select_range(0, "end"))

        def guardar():
            dni      = campos["dni"].get().strip()
            nombre   = campos["nombre"].get().strip()
            apellido = campos["apellido"].get().strip()
            celular  = campos["celular"].get().strip()
            if not all([dni, nombre, apellido, celular]):
                messagebox.showerror("Faltan datos",
                    "DNI, Nombre, Apellido y Celular son obligatorios.", parent=win)
                return
            if not dni.isdigit() or not (5 <= len(dni) <= 9):
                messagebox.showerror("DNI inválido",
                    "El DNI debe tener entre 5 y 9 dígitos numéricos.", parent=win)
                return
            cel_limpio = celular.replace(" ", "").replace("-", "")
            if not cel_limpio.isdigit() or len(cel_limpio) < 6:
                messagebox.showerror("Celular inválido",
                    "El celular debe contener solo números.", parent=win)
                return
            plan_idx = combo.current()
            if plan_idx < 0 or not plan_ids:
                messagebox.showerror("Plan requerido",
                    "Seleccioná un plan. Si no hay planes creá uno primero.", parent=win)
                return
            plan_id = plan_ids[plan_idx]
            fn = campos["fecha_nacimiento"].get().strip() or None
            if fn:
                try:
                    datetime.strptime(fn, "%Y-%m-%d")
                except ValueError:
                    messagebox.showerror("Fecha inválida",
                        "Fecha de nacimiento debe ser AAAA-MM-DD (ej: 1990-03-15).", parent=win)
                    return
            mail = campos["email"].get().strip() or None
            if mail and ("@" not in mail or "." not in mail.split("@")[-1]):
                messagebox.showerror("Email inválido",
                    "El email no tiene un formato válido.", parent=win)
                return
            obs  = campos["observaciones"].get().strip() or None
            fecha_pago = None
            if not socio and var_pago_ya.get():
                fecha_pago, error = db.validar_fecha_pago(var_fecha_pago.get())
                if error:
                    messagebox.showerror("Fecha de pago inválida", error, parent=win)
                    return
            if socio:
                ok, msg = db.editar_socio(socio["id"], dni, nombre, apellido, celular,
                                          plan_id, fn, mail, obs)
                if not ok:
                    messagebox.showerror("No se guardó", msg, parent=win)
                    return
                messagebox.showinfo("Guardado", msg, parent=win)
            else:
                ok, msg = db.alta_socio(dni, nombre, apellido, celular, plan_id, fn, mail, obs)
                if not ok:
                    inactivo = db.get_socio_inactivo_por_dni(dni)
                    if inactivo:
                        resp = messagebox.askyesno(
                            "Socio dado de baja",
                            f"{apellido}, {nombre} ya existe pero está dado de baja.\n"
                            "¿Querés reactivarlo con los datos ingresados?",
                            parent=win)
                        if not resp:
                            return
                        db.reactivar_socio(inactivo["id"], nombre, apellido, celular,
                                           plan_id, fn, mail, obs)
                        if var_pago_ya.get():
                            vence = db.registrar_pago(inactivo["id"], fecha_pago)
                            messagebox.showinfo("Reactivado",
                                f"Socio reactivado correctamente.\nVence: {vence}", parent=win)
                        else:
                            messagebox.showinfo("Reactivado",
                                "Socio reactivado correctamente.", parent=win)
                    else:
                        messagebox.showerror("Error", msg, parent=win)
                        return
                else:
                    if var_pago_ya.get():
                        nuevo = db.get_socio_por_dni(dni)
                        if nuevo:
                            vence = db.registrar_pago(nuevo["id"], fecha_pago)
                            msg += f"\nPago registrado — vence: {vence}"
                    messagebox.showinfo("Guardado", msg, parent=win)
            win.destroy()
            self._actualizar_lista()

        def dar_baja():
            if messagebox.askyesno("Baja",
                f"¿Dar de baja a {socio['nombre']} {socio['apellido']}?", parent=win):
                db.baja_socio(socio["id"])
                win.destroy()
                self._actualizar_lista()

        # Historial de pagos
        if socio:
            tk.Label(win, text="Últimos pagos", font=FONT_BOLD,
                     fg=T("ACENTO"), bg=T("BG")).pack(pady=(10, 2))
            f_pagos = tk.Frame(win, bg=T("BG"))
            f_pagos.pack(fill="x", padx=20)

            def mostrar_ultimos_pagos():
                for w in f_pagos.winfo_children():
                    w.destroy()
                pagos = db.get_pagos_socio(socio["id"])
                for p in pagos[:4]:
                    tk.Label(f_pagos,
                        text=f"  Pago: {p['fecha_pago']}  |  Vence: {p['fecha_vencimiento']}  |  {p['meses']} mes(es)",
                        fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w")
                if not pagos:
                    tk.Label(f_pagos, text="  Sin pagos registrados.",
                             fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w")

            mostrar_ultimos_pagos()
            boton(win, "🧾 Ver / borrar pagos",
                  lambda: self._ventana_pagos(socio, win, mostrar_ultimos_pagos),
                  color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(pady=(6, 0))

        fb = tk.Frame(win, bg=T("BG"))
        fb.pack(pady=14, padx=20, fill="x")
        boton(fb, "💾 Guardar", guardar).pack(side="left", padx=4)
        if socio:
            boton(fb, "🗑 Dar de baja", dar_baja,
                  color=ERROR, fg="white").pack(side="left", padx=4)
        boton(fb, "Cancelar", win.destroy,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right", padx=4)

    # ══════════════════════════════════════════════════════════════════════════
    def _ventana_pagos(self, socio, padre, al_cambiar=None):
        """Todos los pagos del socio, con opción de borrar uno mal cargado."""
        win = tk.Toplevel(padre)
        win.title(f"Pagos — {socio['apellido']}, {socio['nombre']}")
        win.configure(bg=T("BG"))
        win.resizable(False, False)
        win.transient(padre)
        win.grab_set()

        def cerrar():
            win.destroy()
            if padre.winfo_exists():
                padre.grab_set()  # la ventana de atrás vuelve a ser la activa

        win.protocol("WM_DELETE_WINDOW", cerrar)

        tk.Label(win, text=f"🧾 {socio['apellido']}, {socio['nombre']}",
                 font=FONT_BOLD, fg=T("ACENTO"), bg=T("BG")).pack(anchor="w", padx=16, pady=(14, 2))
        tk.Label(win, text="Si un pago está mal, borralo y cargalo de nuevo desde Pagos.",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=16)
        ft, tree = self._tabla(win, ("Fecha de pago", "Vence", "Meses"))
        tree.configure(height=8)
        ft.pack(fill="both", expand=True, padx=16, pady=8)

        def cargar():
            tree.delete(*tree.get_children())
            for p in db.get_pagos_socio(socio["id"]):
                tree.insert("", "end", iid=p["id"],
                            values=(p["fecha_pago"], p["fecha_vencimiento"], p["meses"]))

        def borrar():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo("Pagos", "Seleccioná un pago de la lista primero.", parent=win)
                return
            fecha, vence, _meses = tree.item(sel[0])["values"]
            quedan = [p["fecha_vencimiento"] for p in db.get_pagos_socio(socio["id"])
                      if p["id"] != int(sel[0])]
            queda = f"La cuota va a quedar con vencimiento {max(quedan)}." if quedan \
                else "El socio va a quedar sin pagos (cuota vencida)."
            if not messagebox.askyesno("Borrar pago",
                    f"¿Borrar el pago del {fecha} (vence {vence})?\n\n{queda}\n"
                    "No se puede deshacer.", parent=win):
                return
            db.borrar_pago(int(sel[0]))
            cargar()
            self._refrescar_listas()
            if al_cambiar:
                al_cambiar()

        fb = tk.Frame(win, bg=T("BG"))
        fb.pack(fill="x", padx=16, pady=(0, 14))
        boton(fb, "🗑 Borrar pago", borrar, color=ERROR, fg="white").pack(side="left")
        boton(fb, "Cerrar", cerrar,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right")
        cargar()

    def _exportar_csv(self):
        import csv
        from tkinter import filedialog
        ruta = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="socios_reyhan.csv",
            title="Exportar socios"
        )
        if not ruta:
            return
        socios = db.buscar_socios("")
        campos = ["id", "dni", "apellido", "nombre", "celular",
                  "plan_nombre", "fecha_alta", "fecha_nacimiento",
                  "email", "observaciones", "vencimiento"]
        try:
            with open(ruta, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
                w.writeheader()
                for s in socios:
                    pagos = db.get_pagos_socio(s["id"])
                    s["vencimiento"] = pagos[0]["fecha_vencimiento"] if pagos else ""
                    w.writerow(s)
            messagebox.showinfo("Exportado", f"CSV guardado en:\n{ruta}")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # PAGOS
    # ══════════════════════════════════════════════════════════════════════════
    def mostrar_pagos(self):
        self._seccion_actual = self.mostrar_pagos
        self._limpiar()
        self._titulo("💰 Registrar Pago")

        tk.Label(self.contenido, text="Buscá al socio y hacé doble click para registrar el pago:",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24)

        bar = tk.Frame(self.contenido, bg=T("BG"))
        bar.pack(fill="x", padx=24, pady=4)
        self.var_buscar_pago = tk.StringVar()
        self.var_buscar_pago.trace("w", lambda *a: self._actualizar_lista_pagos())
        entrada(bar, textvariable=self.var_buscar_pago, width=36).pack(side="left", ipady=4)

        cols = ("DNI", "Apellido", "Nombre", "Último pago", "Vence", "Estado", "📝 Notas")
        ft, self.tree_pagos = self._tabla(self.contenido, cols)
        self.tree_pagos.column("📝 Notas", width=220, anchor="w")
        self.tree_pagos.tag_configure("con_nota", foreground=WARN)
        ft.pack(fill="both", expand=True, padx=24, pady=8)
        self.tree_pagos.bind("<Double-1>", lambda e: self._registrar_pago_seleccionado())
        tk.Label(self.contenido, text="Doble click para registrar pago",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(pady=4)
        self._actualizar_lista_pagos()

    def _actualizar_lista_pagos(self):
        texto  = self.var_buscar_pago.get() if hasattr(self, "var_buscar_pago") else ""
        socios = db.buscar_socios(texto)
        self.tree_pagos.delete(*self.tree_pagos.get_children())
        for s in socios:
            pagos   = db.get_pagos_socio(s["id"])
            ultimo  = pagos[0] if pagos else None
            vigente = db.cuota_vigente(s["id"])
            self.tree_pagos.insert("", "end", iid=s["id"], values=(
                s["dni"], s["apellido"], s["nombre"],
                ultimo["fecha_pago"]        if ultimo else "—",
                ultimo["fecha_vencimiento"] if ultimo else "—",
                "✅ Al día" if vigente else "❌ Vencida",
                self._nota_corta(s)
            ), tags=("con_nota",) if s.get("observaciones") else ())

    def _registrar_pago_seleccionado(self):
        sel = self.tree_pagos.selection()
        if not sel:
            return
        socio = db.get_socio_por_id(int(sel[0]))
        if not socio:
            return

        win = tk.Toplevel(self)
        win.title(f"Pago — {socio['apellido']}, {socio['nombre']}")
        win.configure(bg=T("BG"))
        win.resizable(False, False)
        win.grab_set()

        tk.Label(win, text=f"{socio['apellido']}, {socio['nombre']}",
                 font=FONT_TITULO, fg=T("ACENTO"), bg=T("BG")).pack(pady=(16, 4), padx=20)
        tk.Label(win, text=f"DNI: {socio['dni']}  |  Plan: {socio['plan_nombre'] or '-'}",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(pady=(0, 10))
        if socio.get("observaciones"):
            tk.Label(win, text=self._nota_corta(socio), fg=WARN, bg=T("BG"),
                     font=FONT_BOLD, wraplength=420, justify="left").pack(padx=20, pady=(0, 8))

        f1 = tk.Frame(win, bg=T("BG"))
        f1.pack(fill="x", padx=20, pady=4)
        tk.Label(f1, text="Fecha de pago:", fg=T("TEXT"), bg=T("BG"),
                 font=FONT_SMALL, width=18, anchor="w").pack(side="left")
        var_fecha = tk.StringVar(value=date.today().strftime("%Y-%m-%d"))
        ent_fecha = entrada(f1, textvariable=var_fecha, width=16)
        ent_fecha.pack(side="left", ipady=3)
        ent_fecha.bind("<FocusIn>", lambda e: ent_fecha.select_range(0, "end"))
        tk.Label(f1, text="  (AAAA-MM-DD — click para editar)", fg=T("TEXT_DIM"), bg=T("BG"),
                 font=FONT_SMALL).pack(side="left")

        f2 = tk.Frame(win, bg=T("BG"))
        f2.pack(fill="x", padx=20, pady=4)
        tk.Label(f2, text="Cantidad de meses:", fg=T("TEXT"), bg=T("BG"),
                 font=FONT_SMALL, width=18, anchor="w").pack(side="left")
        var_meses = tk.IntVar(value=1)
        tk.Spinbox(f2, from_=1, to=12, textvariable=var_meses,
                   width=4, bg=T("ENTRADA_BG"), fg=T("TEXT"),
                   font=FONT_LABEL, relief="flat",
                   buttonbackground=T("SEP")).pack(side="left")

        lbl_vence = tk.Label(win, text="", fg=OK, bg=T("BG"), font=FONT_BOLD)
        lbl_vence.pack(pady=6)

        def preview(*a):
            try:
                v = db.calcular_vencimiento(var_fecha.get(), var_meses.get())
                lbl_vence.config(text=f"Vencimiento calculado: {v}", fg=OK)
            except Exception:
                lbl_vence.config(text="Fecha inválida", fg=ERROR)

        var_fecha.trace("w", preview)
        var_meses.trace("w", preview)
        preview()

        def confirmar():
            fecha, error = db.validar_fecha_pago(var_fecha.get())
            if error:
                messagebox.showerror("Fecha inválida", error, parent=win)
                return
            try:
                meses = int(var_meses.get())
            except (ValueError, TypeError, tk.TclError):
                messagebox.showerror("Meses inválido", "Cantidad de meses debe ser un número.", parent=win)
                return
            if not 1 <= meses <= 12:
                messagebox.showerror("Meses inválido", "La cantidad de meses debe ser entre 1 y 12.", parent=win)
                return
            try:
                vence = db.registrar_pago(socio["id"], fecha, meses)
                messagebox.showinfo("Listo", f"Pago registrado.\nVence: {vence}", parent=win)
                win.destroy()
                self._actualizar_lista_pagos()
            except Exception as e:
                messagebox.showerror("Error", str(e), parent=win)

        fb = tk.Frame(win, bg=T("BG"))
        fb.pack(pady=14, padx=20, fill="x")
        boton(fb, "✅ Confirmar Pago", confirmar).pack(side="left", padx=4)
        boton(fb, "🧾 Ver / borrar pagos", lambda: self._ventana_pagos(socio, win),
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="left", padx=4)
        boton(fb, "Cancelar", win.destroy,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right", padx=4)

    # ══════════════════════════════════════════════════════════════════════════
    # PLANES
    # ══════════════════════════════════════════════════════════════════════════
    def mostrar_planes(self):
        self._seccion_actual = self.mostrar_planes
        self._limpiar()
        self._titulo("📋 Planes y Precios")

        tk.Label(self.contenido,
                 text="Doble click para editar. Un plan desactivado no aparece en nuevas altas pero no se pierde.",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL
                 ).pack(anchor="w", padx=24, pady=(0, 6))

        cols = ("ID", "Nombre", "Precio", "Estado")
        ft, self.tree_planes = self._tabla(self.contenido, cols)
        self.tree_planes.column("ID",     width=40,  anchor="center")
        self.tree_planes.column("Nombre", width=360, anchor="w")
        self.tree_planes.column("Precio", width=100, anchor="center")
        self.tree_planes.column("Estado", width=100, anchor="center")
        ft.pack(fill="x", padx=24, pady=8)
        self.tree_planes.bind("<Double-1>", lambda e: self._editar_plan_sel())

        fb = tk.Frame(self.contenido, bg=T("BG"))
        fb.pack(fill="x", padx=24, pady=4)
        boton(fb, "+ Agregar Plan",        self._agregar_plan).pack(side="left", padx=4)
        boton(fb, "✅ Activar",             self._activar_plan_sel,
              color=OK, fg="white").pack(side="left", padx=4)
        boton(fb, "⏸ Desactivar",          self._desactivar_plan_sel,
              color="#555", fg="white").pack(side="left", padx=4)
        boton(fb, "🗑 Borrar definitivo",   self._borrar_plan_sel,
              color=ERROR, fg="white").pack(side="left", padx=4)

        self._actualizar_planes()

    def _actualizar_planes(self):
        self.tree_planes.delete(*self.tree_planes.get_children())
        for p in db.get_planes(solo_activos=False):
            estado = "✅ Activo" if p["activo"] else "⏸ Inactivo"
            self.tree_planes.insert("", "end", iid=p["id"],
                values=(p["id"], p["nombre"], f"${p['precio']:.2f}", estado))

    def _agregar_plan(self):
        self._ventana_plan()

    def _editar_plan_sel(self):
        sel = self.tree_planes.selection()
        if not sel:
            return
        planes = {p["id"]: p for p in db.get_planes(solo_activos=False)}
        plan   = planes.get(int(sel[0]))
        if plan:
            self._ventana_plan(plan)

    def _ventana_plan(self, plan=None):
        win = tk.Toplevel(self)
        win.title("Nuevo Plan" if not plan else "Editar Plan")
        win.configure(bg=T("BG"))
        win.resizable(False, False)
        win.grab_set()

        tk.Label(win, text="Nombre del plan:", fg=T("TEXT"), bg=T("BG"),
                 font=FONT_SMALL).pack(anchor="w", padx=20, pady=(16, 2))
        var_nombre = tk.StringVar(value=plan["nombre"] if plan else "")
        entrada(win, textvariable=var_nombre, width=36).pack(padx=20, ipady=4)

        tk.Label(win, text="Precio ($):", fg=T("TEXT"), bg=T("BG"),
                 font=FONT_SMALL).pack(anchor="w", padx=20, pady=(10, 2))
        var_precio = tk.StringVar(value=str(plan["precio"]) if plan else "0")
        entrada(win, textvariable=var_precio, width=16).pack(padx=20, ipady=4, anchor="w")

        def guardar():
            nombre = var_nombre.get().strip()
            if not nombre:
                messagebox.showerror("Error", "El nombre no puede estar vacío.", parent=win)
                return
            try:
                precio = float(var_precio.get().replace(",", "."))
            except ValueError:
                messagebox.showerror("Error", "Precio inválido.", parent=win)
                return
            if plan:
                db.editar_plan(plan["id"], nombre, precio)
            else:
                db.agregar_plan(nombre, precio)
            win.destroy()
            self._actualizar_planes()

        fb = tk.Frame(win, bg=T("BG"))
        fb.pack(pady=14, padx=20, fill="x")
        boton(fb, "💾 Guardar", guardar).pack(side="left", padx=4)
        boton(fb, "Cancelar", win.destroy,
              color=T("BTN_CANCEL"), fg=T("BTN_CANCEL_FG")).pack(side="right", padx=4)

    def _activar_plan_sel(self):
        sel = self.tree_planes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un plan primero.")
            return
        db.activar_plan(int(sel[0]))
        self._actualizar_planes()

    def _desactivar_plan_sel(self):
        sel = self.tree_planes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un plan primero.")
            return
        if messagebox.askyesno("Desactivar",
                "¿Desactivar este plan?\nNo aparecerá en nuevas altas pero los socios que lo tienen no se ven afectados."):
            db.desactivar_plan(int(sel[0]))
            self._actualizar_planes()

    def _borrar_plan_sel(self):
        sel = self.tree_planes.selection()
        if not sel:
            messagebox.showwarning("Atención", "Seleccioná un plan primero.")
            return
        plan_id = int(sel[0])
        ok, msg = db.borrar_plan(plan_id)
        if not ok:
            messagebox.showerror("No se puede borrar", msg)
            return
        if messagebox.askyesno("Borrar definitivo",
                "⚠️ Esto borra el plan permanentemente.\n¿Confirmar?"):
            db.borrar_plan_definitivo(plan_id)
            self._actualizar_planes()

    # ══════════════════════════════════════════════════════════════════════════
    # PUERTA
    # ══════════════════════════════════════════════════════════════════════════
    def mostrar_puerta(self):
        self._seccion_actual = self.mostrar_puerta
        self._limpiar()
        self._titulo("🚪 Configuración de Puerta")

        cfg = puerta.cfg
        self._hid_devices = []

        # ── Estado del sistema ────────────────────────────────────────────────
        fc = tk.Frame(self.contenido, bg=T("CARD_BG"), padx=20, pady=14)
        fc.pack(fill="x", padx=24, pady=(4, 8))
        tk.Label(fc, text="Estado del sistema",
                 font=FONT_BOLD, fg=T("ACENTO"), bg=T("CARD_BG")).pack(anchor="w")
        self.lbl_estado_puerta = tk.Label(
            fc, text="● Sistema activo — esperando DNI de socios",
            font=FONT_LABEL, fg=OK, bg=T("CARD_BG"))
        self.lbl_estado_puerta.pack(anchor="w", pady=(4, 0))
        tk.Label(fc,
                 text="El sistema lee el DNI del teclado numérico y abre la puerta automáticamente si el socio está al día.",
                 fg=T("TEXT_DIM"), bg=T("CARD_BG"), font=FONT_SMALL).pack(anchor="w", pady=(2, 0))

        # ── PASO 1 ────────────────────────────────────────────────────────────
        tk.Label(self.contenido, text="PASO 1  —  Conectar el USB Relay (la llave de la puerta)",
                 font=FONT_BOLD, fg=T("TEXT"), bg=T("BG")).pack(anchor="w", padx=24, pady=(14, 2))
        tk.Label(self.contenido,
                 text="El USB Relay es el dispositivo que conectás a la PC y que abre físicamente la puerta.\n"
                      "Enchufalo al puerto USB y hacé click en «Buscar USB Relay».",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24)

        f1 = tk.Frame(self.contenido, bg=T("BG"))
        f1.pack(fill="x", padx=24, pady=6)
        boton(f1, "🔍 Buscar USB Relay", self._detectar_hid,
              color="#3a7bd5", fg="white").pack(side="left", padx=(0, 10))

        saved_vid = cfg.get("vid", 0)
        initial = (f"✅ Relay guardado: VID:{saved_vid:#06x} — hacé click en Buscar para confirmar"
                   if saved_vid else "— Hacé click en «Buscar USB Relay» para ver los dispositivos —")
        self.var_device = tk.StringVar(value=initial)
        self.combo_device = ttk.Combobox(f1, textvariable=self.var_device,
                                         state="readonly", width=52)
        self.combo_device.pack(side="left")

        tk.Label(self.contenido,
                 text="Una vez que aparezca la lista, seleccioná el que dice «Relay» o el que tiene\n"
                      "el VID/PID del dispositivo que te indicaron. Si no sabés cuál es, probá cada uno con «Probar apertura».",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24, pady=(2, 0))

        # ── PASO 2 ────────────────────────────────────────────────────────────
        tk.Frame(self.contenido, bg=T("SEP"), height=1).pack(fill="x", padx=24, pady=10)
        tk.Label(self.contenido, text="PASO 2  —  Cuántos segundos queda abierta la puerta",
                 font=FONT_BOLD, fg=T("TEXT"), bg=T("BG")).pack(anchor="w", padx=24, pady=(0, 2))
        tk.Label(self.contenido,
                 text="Es el tiempo que la puerta permanece desbloqueada después de que el socio pone el DNI.\n"
                      "Recomendado: 3 segundos. Aumentá si la puerta cierra muy rápido antes de que pase.",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24)

        f4 = tk.Frame(self.contenido, bg=T("BG"))
        f4.pack(fill="x", padx=24, pady=6)
        tk.Label(f4, text="Segundos abierta:", fg=T("TEXT"), bg=T("BG"),
                 font=FONT_SMALL, anchor="w").pack(side="left", padx=(0, 8))
        self.var_tiempo = tk.IntVar(value=cfg.get("tiempo_apertura", 3))
        tk.Spinbox(f4, from_=1, to=10, textvariable=self.var_tiempo,
                   width=4, bg=T("ENTRADA_BG"), fg=T("TEXT"),
                   font=FONT_LABEL, relief="flat",
                   buttonbackground=T("SEP")).pack(side="left")
        tk.Label(f4, text="  (mínimo 1 — máximo 10)", fg=T("TEXT_DIM"), bg=T("BG"),
                 font=FONT_SMALL).pack(side="left")

        # ── PASO 3 ────────────────────────────────────────────────────────────
        tk.Frame(self.contenido, bg=T("SEP"), height=1).pack(fill="x", padx=24, pady=10)
        tk.Label(self.contenido, text="PASO 3  —  Guardar y verificar",
                 font=FONT_BOLD, fg=T("TEXT"), bg=T("BG")).pack(anchor="w", padx=24, pady=(0, 4))

        fb = tk.Frame(self.contenido, bg=T("BG"))
        fb.pack(fill="x", padx=24, pady=2)
        boton(fb, "💾 Guardar configuración", self._guardar_config_puerta
              ).pack(side="left", padx=(0, 6))
        boton(fb, "🔌 Verificar conexión", self._test_conexion_puerta,
              color="#3a7bd5", fg="white").pack(side="left", padx=(0, 6))
        boton(fb, "🚪 Probar apertura (2 seg)", self._test_apertura_puerta,
              color="#555", fg="white").pack(side="left")

        tk.Label(self.contenido,
                 text="Guardá primero, luego verificá la conexión. Si dice OK, hacé «Probar apertura» para confirmar que la puerta se abre.",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24, pady=(4, 0))

        self.lbl_test = tk.Label(self.contenido, text="", font=FONT_BOLD, bg=T("BG"))
        self.lbl_test.pack(anchor="w", padx=24, pady=(6, 0))

        # ── Modo prueba ───────────────────────────────────────────────────────
        tk.Frame(self.contenido, bg=T("SEP"), height=1).pack(fill="x", padx=24, pady=10)
        tk.Label(self.contenido, text="Modo prueba (sin hardware)",
                 font=FONT_BOLD, fg=T("TEXT"), bg=T("BG")).pack(anchor="w", padx=24, pady=(0, 2))
        tk.Label(self.contenido,
                 text="Activalo si querés probar el sistema SIN que la puerta se abra físicamente.\n"
                      "Útil para capacitar al personal o probar la pantalla. Desactivarlo cuando el sistema esté en uso real.",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24)
        f5 = tk.Frame(self.contenido, bg=T("BG"))
        f5.pack(fill="x", padx=24, pady=4)
        self.var_sim = tk.BooleanVar(value=cfg.get("simulacion", False))
        tk.Checkbutton(f5, text="Activar modo prueba — la puerta NO se abre físicamente",
                       variable=self.var_sim,
                       bg=T("BG"), fg=T("TEXT"), selectcolor=T("ENTRADA_BG"),
                       activebackground=T("BG"), activeforeground=T("TEXT"),
                       font=FONT_SMALL).pack(side="left")

        # ── Probar carteles ───────────────────────────────────────────────────
        tk.Frame(self.contenido, bg=T("SEP"), height=1).pack(fill="x", padx=24, pady=10)
        tk.Label(self.contenido, text="Probar pantalla del socio",
                 font=FONT_BOLD, fg=T("TEXT"), bg=T("BG")).pack(anchor="w", padx=24, pady=(0, 2))
        tk.Label(self.contenido,
                 text="Muestra en la pantalla exterior cómo ve el socio cada situación, sin necesidad de ingresar un DNI real.",
                 fg=T("TEXT_DIM"), bg=T("BG"), font=FONT_SMALL).pack(anchor="w", padx=24)

        fb2 = tk.Frame(self.contenido, bg=T("BG"))
        fb2.pack(fill="x", padx=24, pady=6)
        boton(fb2, "✅ Socio al día — acceso OK",
              lambda: self._simular_cartel("ok"),
              color=OK, fg="white").pack(side="left", padx=(0, 6))
        boton(fb2, "❌ Socio con cuota vencida",
              lambda: self._simular_cartel("vencida"),
              color=ERROR, fg="white").pack(side="left", padx=(0, 6))
        boton(fb2, "⚠️ DNI no registrado en el sistema",
              lambda: self._simular_cartel("no_encontrado"),
              color=WARN, fg="white").pack(side="left")

    def _simular_cartel(self, tipo):
        """Dispara el cartel en la ventana de acceso como si llegara un socio real."""
    def _activar_monitor(self):
        """Devuelve el foco al campo DNI del monitor externo."""
        ventana = self._buscar_ventana_acceso()
        if ventana:
            try:
                ventana.focus_force()
                ventana.entry_dni.focus_set()
            except Exception:
                pass

    def _buscar_ventana_acceso(self):
        try:
            for w in self.winfo_toplevel().winfo_children():
                if hasattr(w, '_estado_ok'):
                    return w
            root = self.winfo_toplevel().master
            if root:
                for w in root.winfo_children():
                    if hasattr(w, '_estado_ok'):
                        return w
        except Exception:
            pass
        return None

    def _simular_cartel(self, tipo):
        ventana = self._buscar_ventana_acceso()
        if not ventana:
            messagebox.showwarning("Sin pantalla de acceso",
                "No se detectó la ventana de acceso activa.\nAsegurate de que el monitor externo esté conectado y el sistema iniciado.",
                parent=self)
            return

        from datetime import timedelta
        socio_demo = {"nombre": "Demo", "apellido": "Test"}
        if tipo == "ok":
            socio_demo["vencimiento"] = (date.today() + timedelta(days=20)).strftime("%Y-%m-%d")
            ventana._estado_ok(socio_demo)
        elif tipo == "vencida":
            socio_demo["vencimiento"] = (date.today() - timedelta(days=3)).strftime("%Y-%m-%d")
            socio_demo["observaciones"] = "Debe $500"  # para ver cómo sale la nota
            ventana._estado_vencida(socio_demo)
        else:
            ventana._estado_no_encontrado()

    def _detectar_hid(self):
        dispositivos = listar_dispositivos_hid()
        self._hid_devices = dispositivos
        if not dispositivos:
            self.combo_device.configure(values=["— No se encontraron dispositivos HID —"])
            self.combo_device.current(0)
            self.lbl_test.config(text="No se encontraron dispositivos HID.", fg=ERROR)
            return

        def label(d):
            desc = d.get("product_string") or d.get("manufacturer_string") or "Desconocido"
            return f"VID:{d['vendor_id']:#06x}  PID:{d['product_id']:#06x}  —  {desc}"

        labels = [label(d) for d in dispositivos]
        self.combo_device.configure(values=labels)

        # Preseleccionar por VID+PID (estable) o por path como fallback
        saved_vid  = puerta.cfg.get("vid", 0)
        saved_pid  = puerta.cfg.get("pid", 0)
        saved_path = puerta.cfg.get("device_path", "")
        for i, d in enumerate(dispositivos):
            match_vp = saved_vid and saved_pid and \
                       d.get("vendor_id") == saved_vid and d.get("product_id") == saved_pid
            p = d.get("path", b"")
            if isinstance(p, bytes):
                p = p.decode("utf-8", errors="replace")
            match_path = p == saved_path
            if match_vp or match_path:
                self.combo_device.current(i)
                self.lbl_test.config(
                    text=f"{len(dispositivos)} dispositivo(s) encontrado(s) — dispositivo guardado preseleccionado.",
                    fg=OK)
                return

        self.combo_device.current(0)
        self.lbl_test.config(
            text=f"{len(dispositivos)} dispositivo(s) encontrado(s) — seleccioná el relé y guardá.",
            fg=WARN)

    def _guardar_config_puerta(self):
        idx = self.combo_device.current()
        if self._hid_devices and 0 <= idx < len(self._hid_devices):
            dev = self._hid_devices[idx]
            raw = dev.get("path", b"")
            device_path = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
            vid = dev.get("vendor_id", 0)
            pid = dev.get("product_id", 0)
        else:
            device_path = puerta.cfg.get("device_path", "")
            vid = puerta.cfg.get("vid", 0)
            pid = puerta.cfg.get("pid", 0)

        nueva_cfg = {
            "vid":             vid,
            "pid":             pid,
            "device_path":     device_path,
            "tiempo_apertura": self.var_tiempo.get(),
            "simulacion":      self.var_sim.get(),
        }
        puerta.actualizar_config(nueva_cfg)
        messagebox.showinfo("Guardado",
            f"Configuración guardada.\nDispositivo: VID:{vid:#06x} PID:{pid:#06x}")

    def _test_conexion_puerta(self):
        # Aplicar config actual antes de testear
        self._guardar_config_puerta()
        ok, msg = puerta.test_conexion()
        color = OK if ok else ERROR
        self.lbl_test.config(text=msg, fg=color)

    def _test_apertura_puerta(self):
        self._guardar_config_puerta()
        puerta.test_apertura()
        self.lbl_test.config(
            text="Señal de apertura enviada (2 seg). ¿Se abrió la puerta?",
            fg=WARN
        )

    # ══════════════════════════════════════════════════════════════════════════
    # BACKUP
    # ══════════════════════════════════════════════════════════════════════════
    def hacer_backup(self):
        ok, resultado = db.hacer_backup()
        if ok:
            messagebox.showinfo("Backup", f"Backup guardado en:\n{resultado}")
        else:
            messagebox.showerror("Error en Backup", resultado)
        if self._seccion_actual and self._seccion_actual != self.hacer_backup:
            self._seccion_actual()
        else:
            self.mostrar_dashboard()
