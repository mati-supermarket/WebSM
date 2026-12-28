import copy
import json
import re
import shutil
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk


if getattr(sys, "frozen", False):
    executable_dir = Path(sys.executable).resolve().parent
    ROOT = executable_dir.parent if executable_dir.name.lower() == "dist" else executable_dir
else:
    ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "supermarket"
JSON_PATH = SITE / "data" / "works.json"
TEMPLATE = SITE / "work" / "swift-picante.html"


def slugify(value):
    import re
    import unicodedata
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value).strip("-").lower()
    return value


def html_escape(value):
    return (value.replace("&", "&amp;").replace('"', "&quot;")
                 .replace("<", "&lt;").replace(">", "&gt;"))


def html_unescape(value):
    import html
    return html.unescape(value)


class WorksEditor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Supermarket — Works Editor")
        self.geometry("1180x780")
        self.minsize(980, 680)
        self.configure(background="#EFEFED")
        self.works = []
        self.selected_position = None
        self.load()
        self.build_ui()
        self.refresh_list()

    def load(self):
        if JSON_PATH.exists():
            data = json.loads(JSON_PATH.read_text(encoding="utf-8"))
            self.works = data.get("works", [])
        else:
            JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
            self.works = []
        for work in self.works:
            if "media" not in work:
                work["media"] = self.extract_media(work)

    def build_ui(self):
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(".", background="#EFEFED", foreground="#000000", font=("Segoe UI", 10))
        style.configure("Header.TFrame", background="#FFFF00")
        style.configure("Header.TLabel", background="#FFFF00", foreground="#000000",
                        font=("Segoe UI", 20, "bold"))
        style.configure("Sidebar.TFrame", background="#F8F8F7")
        style.configure("Editor.TFrame", background="#EFEFED")
        style.configure("Section.TLabel", background="#EFEFED", foreground="#000000",
                        font=("Segoe UI", 11, "bold"))
        style.configure("Muted.TLabel", background="#EFEFED", foreground="#6D6D6A",
                        font=("Segoe UI", 9))
        style.configure("TEntry", fieldbackground="#FFFFFF", borderwidth=1)
        style.map("TEntry", bordercolor=[("focus", "#FF82FF")])
        style.configure("Action.TButton", background="#000000", foreground="#FFFFFF",
                        borderwidth=0, focusthickness=0, padding=(13, 8),
                        font=("Segoe UI", 9, "bold"))
        style.map("Action.TButton",
                  background=[("active", "#FF82FF"), ("pressed", "#E96FE9")],
                  foreground=[("active", "#000000"), ("pressed", "#000000")])
        style.configure("Accent.TButton", background="#FF82FF", foreground="#000000",
                        borderwidth=0, padding=(13, 8), font=("Segoe UI", 9, "bold"))
        style.map("Accent.TButton", background=[("active", "#FFFF00"), ("pressed", "#D96FD9")])

        header = ttk.Frame(self, style="Header.TFrame", height=74)
        header.pack(fill=tk.X)
        header.pack_propagate(False)
        ttk.Label(header, text="SUPERMARKET  /  WORKS", style="Header.TLabel").pack(side=tk.LEFT, padx=24)
        ttk.Label(header, text="EDITOR", style="Header.TLabel",
                  font=("Segoe UI", 11, "bold")).pack(side=tk.RIGHT, padx=24)

        body = ttk.Frame(self)
        body.pack(fill=tk.BOTH, expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        left = ttk.Frame(body, style="Sidebar.TFrame", padding=(18, 18, 18, 12), width=330)
        left.grid(row=0, column=0, sticky="nsew")
        left.grid_propagate(False)
        ttk.Label(left, text="WORKS", style="Section.TLabel",
                  background="#F8F8F7").pack(anchor="w")
        self.count_label = ttk.Label(left, text="", style="Muted.TLabel", background="#F8F8F7")
        self.count_label.pack(anchor="w", pady=(2, 12))
        self.listbox = tk.Listbox(left, width=38, height=28, bd=0, highlightthickness=1,
                                  highlightbackground="#C7C7C1", highlightcolor="#FF82FF",
                                  relief=tk.FLAT, background="#FFFFFF", foreground="#000000",
                                  selectbackground="#FF82FF", selectforeground="#000000",
                                  activestyle="none", font=("Segoe UI", 10))
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.listbox.bind("<<ListboxSelect>>", lambda _e: self.select())
        self.drag_start_index = None
        self.drag_moved = False
        self.listbox.bind("<Button-1>", self.start_drag)
        self.listbox.bind("<B1-Motion>", self.drag_over)
        self.listbox.bind("<ButtonRelease-1>", self.finish_drag)
        nav = ttk.Frame(left, style="Sidebar.TFrame")
        nav.pack(fill=tk.X, pady=(12, 0))
        for col in range(4):
            nav.columnconfigure(col, weight=1)
        ttk.Button(nav, text="SUBIR", style="Action.TButton", command=lambda: self.move(-1)).grid(row=0, column=0, sticky="ew", padx=(0, 3))
        ttk.Button(nav, text="BAJAR", style="Action.TButton", command=lambda: self.move(1)).grid(row=0, column=1, sticky="ew", padx=3)
        ttk.Button(nav, text="+ NUEVO", style="Accent.TButton", command=self.new).grid(row=0, column=2, sticky="ew", padx=3)
        ttk.Button(nav, text="BORRAR", style="Action.TButton", command=self.delete).grid(row=0, column=3, sticky="ew", padx=(3, 0))
        position = ttk.Frame(left, style="Sidebar.TFrame")
        position.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(position, text="Posición en la lista web", style="Muted.TLabel",
                  background="#F8F8F7").pack(side=tk.LEFT)
        self.position_entry = tk.StringVar()
        ttk.Entry(position, textvariable=self.position_entry, width=5).pack(side=tk.LEFT, padx=(6, 6))
        ttk.Button(position, text="Aplicar posición", style="Accent.TButton",
                   command=self.move_to_position).pack(side=tk.LEFT)
        ttk.Label(left, text="1 = primero en la web. Luego presiona GUARDAR CAMBIOS.",
                  style="Muted.TLabel", background="#F8F8F7").pack(anchor="w", pady=(8, 0))

        right = ttk.Frame(body, style="Editor.TFrame", padding=(28, 22, 28, 12))
        right.grid(row=0, column=1, sticky="nsew")
        ttk.Label(right, text="Editar proyecto", style="Header.TLabel",
                  background="#EFEFED").pack(anchor="w")
        ttk.Label(right, text="Selecciona un work a la izquierda para cargar sus datos.",
                  style="Muted.TLabel").pack(anchor="w", pady=(2, 16))

        form = ttk.Frame(right, style="Editor.TFrame")
        form.pack(fill=tk.BOTH, expand=True)
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)
        self.fields = {}
        for row, (label, key) in enumerate([("Nombre", "name"), ("URL", "url"),
                                            ("Imagen lista", "image"), ("Imagen hero", "hero"),
                                            ("Texto alternativo", "alt")]):
            col = row % 2
            grid_row = row // 2
            box = ttk.Frame(form, style="Editor.TFrame")
            box.grid(row=grid_row, column=col, sticky="new", padx=(0, 12 if col == 0 else 0), pady=(0, 12))
            var = tk.StringVar()
            ttk.Label(box, text=label.upper(), style="Section.TLabel").pack(anchor="w")
            entry = ttk.Entry(box, textvariable=var)
            entry.pack(fill=tk.X, pady=(4, 0))
            if key == "image":
                ttk.Button(box, text="Examinar imagen", style="Accent.TButton",
                           command=lambda: self.choose_image("image")).pack(anchor="e", pady=(6, 0))
            if key == "hero":
                ttk.Button(box, text="Examinar hero", style="Accent.TButton",
                           command=lambda: self.choose_image("hero")).pack(anchor="e", pady=(6, 0))
            self.fields[key] = var

        ttk.Label(form, text="WORK INTRO", style="Section.TLabel").grid(row=3, column=0, columnspan=2, sticky="w")
        self.intro = tk.Text(form, height=5, wrap=tk.WORD, bd=1, relief=tk.SOLID,
                             highlightthickness=1, highlightbackground="#C7C7C1",
                             highlightcolor="#FF82FF", background="#FFFFFF",
                             foreground="#000000", padx=10, pady=8, font=("Segoe UI", 10))
        self.intro.grid(row=4, column=0, columnspan=2, sticky="new", pady=(4, 14))

        ttk.Label(form, text="WORK QUOTE", style="Section.TLabel").grid(row=5, column=0, columnspan=2, sticky="w")
        self.quote = tk.Text(form, height=3, wrap=tk.WORD, bd=1, relief=tk.SOLID,
                             highlightthickness=1, highlightbackground="#C7C7C1",
                             highlightcolor="#FF82FF", background="#FFFFFF",
                             foreground="#000000", padx=10, pady=8, font=("Segoe UI", 10))
        self.quote.grid(row=6, column=0, columnspan=2, sticky="new", pady=(4, 14))

        options = ttk.Frame(form, style="Editor.TFrame")
        options.grid(row=7, column=0, columnspan=2, sticky="ew")
        self.featured = tk.BooleanVar()
        ttk.Checkbutton(options, text="Mostrar en proyectos recientes", variable=self.featured).pack(side=tk.LEFT)
        ttk.Label(options, text="Orden destacado", style="Section.TLabel").pack(side=tk.LEFT, padx=(28, 6))
        self.featured_order = tk.StringVar(value="1")
        ttk.Entry(options, textvariable=self.featured_order, width=6).pack(side=tk.LEFT)

        footer = ttk.Frame(right, style="Editor.TFrame")
        footer.pack(fill=tk.X, pady=(12, 0))
        self.create_pages = tk.BooleanVar(value=True)
        ttk.Checkbutton(footer, text="Crear página individual al agregar",
                        variable=self.create_pages).pack(side=tk.LEFT)
        ttk.Button(footer, text="VISTA PREVIA", style="Accent.TButton",
                   command=self.open_preview).pack(side=tk.RIGHT, padx=(0, 8))
        ttk.Button(footer, text="IMÁGENES / VIDEOS", style="Accent.TButton",
                   command=self.open_media_editor).pack(side=tk.RIGHT, padx=(0, 8))
        ttk.Button(footer, text="APLICAR", style="Accent.TButton",
                   command=self.apply_selected).pack(side=tk.RIGHT)
        ttk.Button(footer, text="GUARDAR CAMBIOS", style="Action.TButton",
                   command=self.save).pack(side=tk.RIGHT, padx=(0, 8))

    def refresh_list(self):
        self.listbox.delete(0, tk.END)
        for work in sorted(self.works, key=lambda item: item.get("order", 0)):
            self.listbox.insert(tk.END, work.get("name", ""))
        if hasattr(self, "count_label"):
            self.count_label.configure(text=f"{len(self.works)} proyectos")

    def selected_index(self):
        selection = self.listbox.curselection()
        if not selection:
            return self.selected_position
        return selection[0]

    def select(self):
        selection = self.listbox.curselection()
        index = selection[0] if selection else self.selected_position
        if index is None:
            return
        self.selected_position = index
        self.position_entry.set(str(index + 1))
        work = sorted(self.works, key=lambda item: item.get("order", 0))[index]
        for key, var in self.fields.items():
            var.set(work.get(key, ""))
        self.intro.delete("1.0", tk.END)
        self.intro.insert("1.0", work.get("intro", "") or "")
        self.quote.delete("1.0", tk.END)
        self.quote.insert("1.0", work.get("quote", "") or "")
        self.featured.set(bool(work.get("featured")))
        self.featured_order.set(str(work.get("featuredOrder") or ""))

    def apply_selected(self):
        index = self.selected_index()
        if index is None:
            messagebox.showwarning("Works Editor", "Selecciona un work.")
            return
        ordered = sorted(self.works, key=lambda item: item.get("order", 0))
        work = ordered[index]
        for key, var in self.fields.items():
            work[key] = var.get().strip()
        work["intro"] = self.intro.get("1.0", tk.END).strip()
        work["quote"] = self.quote.get("1.0", tk.END).strip()
        work["featured"] = self.featured.get()
        try:
            work["featuredOrder"] = int(self.featured_order.get()) if self.featured.get() else None
        except ValueError:
            work["featuredOrder"] = None
        self.refresh_list()

    def new(self):
        name = "Nuevo work"
        slug = slugify(name)
        work = {"name": name, "url": f"/work/{slug}.html", "image": "", "hero": "",
                "alt": name, "intro": "", "quote": "",
                "order": len(self.works) + 1, "featured": False,
                "featuredOrder": None}
        work["_createPage"] = self.create_pages.get()
        self.works.append(work)
        self.refresh_list()
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(tk.END)
        self.select()

    def delete(self):
        index = self.selected_index()
        if index is None:
            return
        if messagebox.askyesno("Eliminar", "¿Eliminar este work de las listas? La página individual se conservará."):
            ordered = sorted(self.works, key=lambda item: item.get("order", 0))
            self.works.remove(ordered[index])
            self.reindex()
            self.refresh_list()

    def move(self, offset):
        index = self.selected_index()
        if index is None:
            return
        ordered = sorted(self.works, key=lambda item: item.get("order", 0))
        target = index + offset
        if 0 <= target < len(ordered):
            ordered[index]["order"], ordered[target]["order"] = ordered[target]["order"], ordered[index]["order"]
            self.refresh_list()
            self.listbox.selection_set(target)
            self.listbox.activate(target)
            self.select()

    def move_to_position(self):
        index = self.selected_index()
        if index is None:
            messagebox.showwarning("Works Editor", "Selecciona un work.")
            return
        try:
            target = int(self.position_entry.get()) - 1
        except ValueError:
            messagebox.showwarning("Works Editor", "Introduce una posición válida.")
            return
        ordered = sorted(self.works, key=lambda item: item.get("order", 0))
        if target < 0 or target >= len(ordered):
            messagebox.showwarning("Works Editor", f"La posición debe estar entre 1 y {len(ordered)}.")
            return
        if index != target:
            ordered[index]["order"], ordered[target]["order"] = ordered[target]["order"], ordered[index]["order"]
        self.refresh_list()
        self.selected_position = target
        self.listbox.selection_set(target)
        self.listbox.activate(target)
        self.position_entry.set(str(target + 1))
        self.select()

    def start_drag(self, event):
        index = self.listbox.nearest(event.y)
        self.drag_start_index = index
        self.drag_moved = False
        return None

    def drag_over(self, event):
        if self.drag_start_index is None:
            return
        target = max(0, min(self.listbox.nearest(event.y), self.listbox.size() - 1))
        if target != self.drag_start_index:
            self.drag_moved = True
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(target)
        self.listbox.activate(target)

    def finish_drag(self, event):
        if self.drag_start_index is None or not self.drag_moved:
            self.drag_start_index = None
            self.drag_moved = False
            self.after_idle(self.select)
            return
        target = max(0, min(self.listbox.nearest(event.y), self.listbox.size() - 1))
        source = self.drag_start_index
        self.drag_start_index = None
        self.drag_moved = False
        ordered = sorted(self.works, key=lambda item: item.get("order", 0))
        if source != target:
            ordered[source]["order"], ordered[target]["order"] = ordered[target]["order"], ordered[source]["order"]
        self.refresh_list()
        self.listbox.selection_set(target)
        self.listbox.activate(target)
        self.select()

    def reindex(self):
        for index, work in enumerate(sorted(self.works, key=lambda item: item.get("order", 0)), 1):
            work["order"] = index

    def choose_image(self, key="image"):
        initial = SITE
        path = filedialog.askopenfilename(initialdir=initial,
                                          filetypes=[("Imágenes", "*.jpg *.jpeg *.png *.webp *.gif")])
        if path:
            selected = Path(path)
            try:
                relative = selected.relative_to(SITE).as_posix()
                self.fields[key].set("/" + relative)
            except ValueError:
                self.fields[key].set(path)

    def resolve_asset(self, value):
        if not value:
            return None
        path = Path(value)
        if path.is_absolute():
            return path if path.exists() else None
        relative = value.lstrip("/")
        candidate = SITE / relative
        return candidate if candidate.exists() else None

    def page_path(self, work):
        url = work.get("url", "")
        filename = url.rstrip("/").split("/")[-1]
        if filename and not filename.endswith(".html"):
            filename += ".html"
        return SITE / "work" / filename

    def extract_media(self, work):
        page = self.page_path(work)
        if not page.exists():
            return []
        content = page.read_text(encoding="utf-8")
        media_match = re.search(r'<div class="work__media">(.*?)<section class="wrap work__credits"', content, re.DOTALL)
        if media_match:
            region = media_match.group(1)
        else:
            body_match = re.search(r'<div class="wrap work__body">(.*?)<section class="wrap work__credits"', content, re.DOTALL)
            if not body_match:
                return []
            region = body_match.group(1)
            intro_match = re.search(r'<div class="work__intro">.*?</div>\s*', region, re.DOTALL)
            if intro_match:
                region = region[intro_match.end():]
        media = []
        # Keep the wrapper layout when it can be identified.
        for tag_match in re.finditer(r'<(?:img|video)\b[^>]*(?:src)="([^"]+)"[^>]*>', region, re.DOTALL):
            src = tag_match.group(1)
            pos = tag_match.start()
            prefix = region[max(0, pos - 180):pos]
            kind = "video" if region[pos:pos + 6].lower().startswith("<video") else "image"
            if "shot--bleed" in prefix:
                layout = "bleed"
            elif "shots--pair" in prefix:
                layout = "pair"
            else:
                layout = "full"
            media.append({"src": "/" + src.lstrip(".").lstrip("/"), "type": kind, "layout": layout})
        return media

    def open_media_editor(self):
        index = self.selected_index()
        if index is None:
            messagebox.showwarning("Works Editor", "Selecciona un work.")
            return
        work = sorted(self.works, key=lambda item: item.get("order", 0))[index]
        media = work.setdefault("media", [])
        window = tk.Toplevel(self)
        window.title("Imágenes y videos del proyecto")
        window.geometry("720x560")
        window.configure(background="#EFEFED")
        window.transient(self)

        listbox = tk.Listbox(window, width=65, height=18, background="#FFFFFF",
                             selectbackground="#FF82FF", activestyle="none")
        listbox.pack(fill=tk.BOTH, expand=True, padx=20, pady=(20, 10))
        layout_var = tk.StringVar(value="full")
        controls = ttk.Frame(window, style="Editor.TFrame")
        controls.pack(fill=tk.X, padx=20)
        ttk.Label(controls, text="Diseño").pack(side=tk.LEFT)
        ttk.Combobox(controls, textvariable=layout_var, state="readonly",
                     values=["full", "pair", "bleed"], width=10).pack(side=tk.LEFT, padx=(6, 12))

        def refresh():
            listbox.delete(0, tk.END)
            for item in media:
                listbox.insert(tk.END, f"[{item.get('type', 'image')}] {item.get('layout', 'full')} — {item.get('src', '')}")

        def selected_media():
            selection = listbox.curselection()
            return selection[0] if selection else None

        def add_media():
            paths = filedialog.askopenfilenames(
                title="Agregar imágenes o videos",
                initialdir=SITE,
                filetypes=[("Media", "*.jpg *.jpeg *.png *.webp *.gif *.mp4 *.webm *.mov")])
            for path in paths:
                selected = Path(path)
                try:
                    relative = selected.relative_to(SITE).as_posix()
                    src = "/" + relative
                except ValueError:
                    src = path
                kind = "video" if selected.suffix.lower() in (".mp4", ".webm", ".mov") else "image"
                media.append({"src": src, "type": kind, "layout": layout_var.get()})
            refresh()

        def delete_media():
            pos = selected_media()
            if pos is not None:
                media.pop(pos)
                refresh()

        def move_media(offset):
            pos = selected_media()
            if pos is None:
                return
            target = pos + offset
            if 0 <= target < len(media):
                media[pos], media[target] = media[target], media[pos]
                refresh()
                listbox.selection_set(target)

        def apply_layout():
            pos = selected_media()
            if pos is not None:
                media[pos]["layout"] = layout_var.get()
                refresh()
                listbox.selection_set(pos)

        ttk.Button(controls, text="Agregar media", style="Accent.TButton", command=add_media).pack(side=tk.LEFT)
        ttk.Button(controls, text="Diseño", style="Accent.TButton", command=apply_layout).pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="↑", style="Action.TButton", command=lambda: move_media(-1)).pack(side=tk.LEFT)
        ttk.Button(controls, text="↓", style="Action.TButton", command=lambda: move_media(1)).pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="Eliminar", style="Action.TButton", command=delete_media).pack(side=tk.LEFT)
        ttk.Label(window, text="Los cambios multimedia se guardan al pulsar GUARDAR CAMBIOS.",
                  style="Muted.TLabel").pack(anchor="w", padx=20, pady=(8, 12))
        refresh()

    def open_preview(self):
        preview = tk.Toplevel(self)
        preview.title("Vista previa del work")
        preview.geometry("760x560")
        preview.configure(background="#EFEFED")
        preview.transient(self)
        preview.resizable(True, True)

        ttk.Label(preview, text="VISTA PREVIA", style="Header.TLabel",
                  background="#EFEFED").pack(anchor="w", padx=20, pady=(16, 10))
        image_frame = tk.Frame(preview, background="#000000", height=300)
        image_frame.pack(fill=tk.BOTH, expand=True, padx=20)
        image_frame.pack_propagate(False)
        image_label = tk.Label(image_frame, background="#000000")
        image_label.pack(fill=tk.BOTH, expand=True)
        title_label = tk.Label(preview, text="", background="#EFEFED", foreground="#000000",
                               font=("Segoe UI", 18, "bold"), anchor="w")
        title_label.pack(fill=tk.X, padx=20, pady=(12, 4))
        intro_label = tk.Label(preview, text="", background="#EFEFED", foreground="#000000",
                               font=("Segoe UI", 10), anchor="nw", justify="left", wraplength=720)
        intro_label.pack(fill=tk.X, padx=20)
        quote_label = tk.Label(preview, text="", background="#EFEFED", foreground="#6D6D6A",
                               font=("Segoe UI", 11, "italic"), anchor="w", wraplength=720)
        quote_label.pack(fill=tk.X, padx=20, pady=(8, 12))

        def refresh(_event=None):
            title_label.configure(text=self.fields["name"].get())
            intro_label.configure(text=self.intro.get("1.0", tk.END).strip())
            quote_label.configure(text=self.quote.get("1.0", tk.END).strip())
            image_path = self.resolve_asset(self.fields["hero"].get() or self.fields["image"].get())
            photo = None
            if image_path:
                try:
                    image = Image.open(image_path)
                    image.thumbnail((720, 300), Image.Resampling.LANCZOS)
                    photo = ImageTk.PhotoImage(image)
                    image_label.configure(image=photo)
                    image_label.image = photo
                except Exception:
                    image_label.configure(image="", text="No se pudo cargar la imagen",
                                          fg="#FFFFFF", bg="#000000")
            else:
                image_label.configure(image="", text="Selecciona una imagen hero",
                                      fg="#FFFFFF", bg="#000000")
            preview.preview_photo = photo

        preview.bind("<Configure>", refresh)
        for var in self.fields.values():
            var.trace_add("write", lambda *_args: refresh())
        self.intro.bind("<<Modified>>", lambda _e: (refresh(), self.intro.edit_modified(False)))
        self.quote.bind("<<Modified>>", lambda _e: (refresh(), self.quote.edit_modified(False)))
        refresh()

    def create_page(self, work):
        if not TEMPLATE.exists():
            raise FileNotFoundError(f"No se encontró la plantilla: {TEMPLATE}")
        url = work.get("url", "")
        filename = url.rstrip("/").split("/")[-1]
        if not filename.endswith(".html"):
            filename += ".html"
        target = SITE / "work" / filename
        if target.exists():
            return
        content = TEMPLATE.read_text(encoding="utf-8")
        old_name = "Swift Picante"
        old_url = "swift-picante.html"
        old_image = "../assets/images/Works/Swift/swift-picantes-portada.webp"
        image = work.get("image", "")
        image_src = "../" + image.lstrip("/") if image.startswith("/assets/") else image
        hero = work.get("hero", "")
        hero_src = "../" + hero.lstrip("/") if hero.startswith("/assets/") else hero
        content = content.replace(old_name, work.get("name", old_name))
        content = content.replace(old_url, filename)
        content = content.replace(old_image, image_src)
        if hero_src:
            content = re.sub(r'(<figure class="work__hero"><img src=")[^"]+', r'\1' + hero_src,
                             content, count=1)
        content = self.apply_page_copy(content, work)
        target.write_text(content, encoding="utf-8")

    def apply_page_copy(self, content, work):
        import re
        intro = html_escape(work.get("intro", "") or "")
        quote = html_escape(work.get("quote", "") or "")
        hero = work.get("hero", "")
        hero_src = "../" + hero.lstrip("/") if hero.startswith("/assets/") else hero
        if hero_src:
            content = re.sub(r'(<figure class="work__hero"><img src=")[^"]+', r'\1' + hero_src,
                             content, count=1)
        content, count = re.subn(
            r'(<div class="work__intro"><p>).*(</p></div>)',
            lambda m: m.group(1) + intro + m.group(2),
            content,
            count=1,
            flags=re.DOTALL,
        )
        content, count = re.subn(
            r'(<p class="work__quote">).*?(</p>)',
            lambda m: m.group(1) + quote + m.group(2),
            content,
            count=1,
            flags=re.DOTALL,
        )
        content = self.apply_media(content, work)
        return content

    def media_source(self, src):
        if not src:
            return ""
        if src.startswith("/assets/"):
            return ".." + src
        if src.startswith("../") or src.startswith("./"):
            return src
        return src

    def media_html(self, media):
        lines = []
        i = 0
        while i < len(media):
            item = media[i]
            layout = item.get("layout", "full")
            src = self.media_source(item.get("src", ""))
            kind = item.get("type", "image")
            if layout == "pair":
                pair = [item]
                if i + 1 < len(media) and media[i + 1].get("layout") == "pair":
                    pair.append(media[i + 1])
                    i += 1
                figures = []
                for pair_item in pair:
                    pair_src = self.media_source(pair_item.get("src", ""))
                    if pair_item.get("type") == "video":
                        figures.append(f'<figure class="shot"><video class="shot shot--video" src="{pair_src}" autoplay muted loop playsinline preload="metadata"></video></figure>')
                    else:
                        figures.append(f'<figure class="shot"><img src="{pair_src}" alt="" loading="lazy"></figure>')
                lines.append('  <div class="wrap"><div class="shots shots--pair">' + "".join(figures) + '</div></div>')
            elif layout == "bleed":
                if kind == "video":
                    lines.append(f'  <figure class="shot shot--bleed"><video class="shot shot--video" src="{src}" autoplay muted loop playsinline preload="metadata"></video></figure>')
                else:
                    lines.append(f'  <figure class="shot shot--bleed"><img src="{src}" alt="" loading="lazy"></figure>')
            else:
                if kind == "video":
                    lines.append(f'  <div class="wrap"><video class="shot shot--video" src="{src}" autoplay muted loop playsinline preload="metadata"></video></div>')
                else:
                    lines.append(f'  <div class="wrap"><figure class="shot"><img src="{src}" alt="" loading="lazy"></figure></div>')
            i += 1
        return "\n".join(lines)

    def apply_media(self, content, work):
        media = work.get("media", [])
        html = self.media_html(media)
        work_media = re.search(r'(<div class="work__media">)(.*?)(</div>\s*</div>\s*<section class="wrap work__credits")', content, re.DOTALL)
        if work_media:
            closing = work_media.group(3)
            content = content[:work_media.start()] + work_media.group(1) + "\n" + html + "\n  " + closing
            return content

        body = re.search(r'<div class="wrap work__body">(.*?)(\n  </div>\s*<section class="wrap work__credits")', content, re.DOTALL)
        if body:
            region = body.group(1)
            intro = re.search(r'<div class="work__intro">.*?</div>\s*', region, re.DOTALL)
            if intro:
                prefix = region[:intro.end()]
                content = content[:body.start(1)] + prefix + "\n" + html + "\n" + content[body.end(1):]
        return content

    def update_existing_pages(self):
        for work in self.works:
            url = work.get("url", "")
            filename = url.rstrip("/").split("/")[-1]
            if not filename:
                continue
            page = SITE / "work" / filename
            if page.exists():
                content = page.read_text(encoding="utf-8")
                page.write_text(self.apply_page_copy(content, work), encoding="utf-8")

    def save(self):
        index = self.selected_index()
        if index is not None:
            ordered = sorted(self.works, key=lambda item: item.get("order", 0))
            work = ordered[index]
            for key, var in self.fields.items():
                work[key] = var.get().strip()
            work["intro"] = self.intro.get("1.0", tk.END).strip()
            work["quote"] = self.quote.get("1.0", tk.END).strip()
            work["featured"] = self.featured.get()
            try:
                work["featuredOrder"] = int(self.featured_order.get()) if self.featured.get() else None
            except ValueError:
                work["featuredOrder"] = None
        self.reindex()
        backup = JSON_PATH.with_suffix(".json.bak")
        if JSON_PATH.exists():
            shutil.copy2(JSON_PATH, backup)
        JSON_PATH.write_text(json.dumps({"works": self.works}, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
        self.update_existing_pages()
        for work in self.works:
            if work.pop("_createPage", False):
                self.create_page(work)
        messagebox.showinfo("Works Editor", "Cambios guardados.")


if __name__ == "__main__":
    WorksEditor().mainloop()
