"""Gestor Móvil — App Android (Kivy) con secciones Agencia, Capacitación y Eventos."""
from __future__ import annotations

import os
import shutil
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

# Permitir ejecutar también en escritorio para pruebas
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.checkbox import CheckBox
from kivy.uix.filechooser import FileChooserListView
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.video import Video
from kivy.utils import get_color_from_hex

from controllers import (
    IMAGE_EXTS, SECTIONS, VIDEO_EXTS, create_entry, create_event,
    delete_entry, delete_event, get_event, import_media_file, list_entries,
    list_events, media_abs_path, parse_dt, update_entry, update_event,
)
from database.models import Event, EventStatus, MediaEntry
from database.session import get_session_factory, init_db, seed_events

# Colores por sección
ACCENTS = {"agencia": "#ec407a", "capacitacion": "#26c6da", "eventos": "#ff9f43"}
BG = "#202020"
CARD_BG = "#2b2b2b"

try:
    from kivy.uix.video import Video  # noqa: F811
    HAS_VIDEO = True
except Exception:  # noqa: BLE001
    HAS_VIDEO = False


def session():
    return get_session_factory()()


def rounded_bg(widget, color, radius=10):
    widget.canvas.before.clear()
    with widget.canvas.before:
        Color(*get_color_from_hex(color))
        r = RoundedRectangle(pos=widget.pos, size=widget.size, radius=[radius])

    def _upd(*_):
        r.pos = widget.pos
        r.size = widget.size
    widget.bind(pos=_upd, size=_upd)


class Card(BoxLayout):
    """Tarjeta multimedia."""

    def __init__(self, entry: MediaEntry, accent: str, on_open, **kw):
        super().__init__(orientation="vertical", spacing=dp(4), padding=dp(8), **kw)
        self.size_hint_y = None
        self.height = dp(240)
        rounded_bg(self, CARD_BG, 12)
        self._on_open = on_open

        thumb = BoxLayout(size_hint_y=None, height=dp(110))
        img = media_abs_path(entry.image_file)
        if img:
            thumb.add_widget(Image(source=str(img), allow_stretch=True,
                                   keep_ratio=False, size_hint=(1, 1)))
        else:
            thumb.add_widget(Label(text=entry.icon, font_size=sp(44),
                                   color=get_color_from_hex(accent)))
        self.add_widget(thumb)

        badges = BoxLayout(size_hint_y=None, height=dp(18), spacing=dp(6))
        if media_abs_path(entry.video_file):
            badges.add_widget(Label(text="🎬", font_size=sp(12)))
        if img:
            badges.add_widget(Label(text="🖼", font_size=sp(12)))
        if entry.link:
            badges.add_widget(Label(text="🔗", font_size=sp(12)))
        badges.add_widget(WidgetSpacer())
        self.add_widget(badges)

        t = Label(text=entry.title, font_size=sp(14), bold=True,
                  color=(1, 1, 1, 1), halign="left", shorten=True,
                  size_hint_y=None, height=dp(20))
        t.bind(size=t.setter("text_size"))
        self.add_widget(t)
        d = Label(text=(entry.description or " ")[:60], font_size=sp(11),
                  color=(0.6, 0.6, 0.6, 1), halign="left", valign="top",
                  shorten=True, size_hint_y=None, height=dp(34))
        d.bind(size=d.setter("text_size"))
        self.add_widget(d)
        self.bind(on_touch_up=lambda _w, t: (on_open(entry), False)[1])


class WidgetSpacer(BoxLayout):
    pass


class EventCard(BoxLayout):
    def __init__(self, event: Event, on_open, **kw):
        super().__init__(orientation="vertical", spacing=dp(4), padding=dp(8), **kw)
        self.size_hint_y = None
        self.height = dp(130)
        rounded_bg(self, CARD_BG, 12)
        self._on_open = on_open
        accent = ACCENTS["eventos"]
        t = Label(text=event.title, font_size=sp(15), bold=True,
                  color=get_color_from_hex(accent), halign="left", shorten=True,
                  size_hint_y=None, height=dp(22))
        t.bind(size=t.setter("text_size"))
        self.add_widget(t)
        when = f"{event.start_at:%d/%m/%Y %H:%M}"
        loc = "Online" if event.is_online else (event.location or "—")
        info = Label(text=f"{when}  ·  {loc}", font_size=sp(11),
                     color=(0.7, 0.7, 0.7, 1), halign="left", shorten=True,
                     size_hint_y=None, height=dp(18))
        info.bind(size=info.setter("text_size"))
        self.add_widget(info)
        cap = event.max_capacity or 0
        pct = min(100, int(100 * event.confirmed_count / cap)) if cap else 0
        bar = BoxLayout(size_hint_y=None, height=dp(10))
        rounded_bg(bar, "#262626", 4)
        fill = BoxLayout()
        fill.size_hint = (max(pct, 2) / 100.0, 1)
        rounded_bg(fill, "#6ccb5f" if pct < 70 else ("#ff9f43" if pct < 90 else "#e81123"), 4)
        bar.add_widget(fill)
        self.add_widget(bar)
        st = Label(text=f"{event.status}  ·  {event.confirmed_count}{'/' + str(cap) if cap else ''} asistentes",
                  font_size=sp(11), color=(0.6, 0.6, 0.6, 1), halign="left",
                  size_hint_y=None, height=dp(18))
        self.add_widget(st)
        self.bind(on_touch_up=lambda _w, t: (on_open(event), False)[1])


def field(label_text, text="", password=False, multiline=False):
    box = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(56 if not multiline else 90), spacing=dp(2))
    box.add_widget(Label(text=label_text, font_size=sp(12), color=(0.7, 0.7, 0.7, 1),
                         size_hint_y=None, height=dp(16), halign="left"))
    ti = TextInput(text=text, password=password, multiline=multiline,
                   size_hint_y=None, height=dp(40 if not multiline else 70))
    box.add_widget(ti)
    box.field = ti
    return box


def make_popup(title, content, size=(None, None)):
    head = Label(text=title, font_size=sp(18), bold=True, size_hint_y=None, height=dp(36))
    box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
    box.add_widget(head)
    scroll = ScrollView(size_hint=(1, 1))
    inner = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
    inner.bind(minimum_height=inner.setter("height"))
    for w in content:
        inner.add_widget(w)
    scroll.add_widget(inner)
    box.add_widget(scroll)
    pop = Popup(title="", content=box, size_hint=(0.92, 0.85))
    return pop


class MediaSectionScreen(BoxLayout):
    """Pantalla de Agencia o Capacitación."""

    def __init__(self, section_key, **kw):
        super().__init__(orientation="vertical", **kw)
        self.section_key = section_key
        self.section_title = SECTIONS[section_key]
        self.accent = ACCENTS[section_key]

        # Cabecera
        head = BoxLayout(size_hint_y=None, height=dp(52), padding=[dp(12), 0])
        head.add_widget(Label(text=self.section_title, font_size=sp(20), bold=True,
                              color=get_color_from_hex(self.accent)))
        head.add_widget(WidgetSpacer())
        btn_add = Button(text=f"＋ Añadir", size_hint_x=None, width=dp(110),
                         background_color=get_color_from_hex(self.accent))
        btn_add.bind(on_press=lambda *_: self._add_entry())
        head.add_widget(btn_add)
        self.add_widget(head)

        # Contenido con scroll
        self.scroll = ScrollView(size_hint=(1, 1))
        self.grid = GridLayout(cols=2, spacing=dp(12), padding=dp(12),
                               size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.scroll.add_widget(self.grid)
        self.add_widget(self.scroll)
        self.refresh()

    def refresh(self):
        self.grid.clear_widgets()
        s = session()
        try:
            entries = list_entries(s, self.section_key)
        finally:
            s.close()
        if not entries:
            self.grid.add_widget(Label(
                text=f"Sin contenido todavía.\nPulsa «＋ Añadir» para crear la primera entrada.",
                color=(0.6, 0.6, 0.6, 1), font_size=sp(14)))
            return
        for e in entries:
            self.grid.add_widget(Card(e, self.accent, self._open_entry))

    def _add_entry(self):
        open_entry_form(self, self.section_key, None, self.refresh)

    def _open_entry(self, entry):
        open_media_viewer(self, entry.id, self.refresh)


class EventsScreen(BoxLayout):
    def __init__(self, **kw):
        super().__init__(orientation="vertical", **kw)
        self.accent = ACCENTS["eventos"]

        head = BoxLayout(size_hint_y=None, height=dp(52), padding=[dp(12), 0])
        head.add_widget(Label(text="Eventos", font_size=sp(20), bold=True,
                              color=get_color_from_hex(self.accent)))
        head.add_widget(WidgetSpacer())
        btn_add = Button(text="＋ Nuevo", size_hint_x=None, width=dp(110),
                         background_color=get_color_from_hex(self.accent))
        btn_add.bind(on_press=lambda *_: open_event_form(self, None, self.refresh))
        head.add_widget(btn_add)
        self.add_widget(head)

        self.scroll = ScrollView(size_hint=(1, 1))
        self.grid = GridLayout(cols=1, spacing=dp(10), padding=dp(12),
                               size_hint_y=None)
        self.grid.bind(minimum_height=self.grid.setter("height"))
        self.scroll.add_widget(self.grid)
        self.add_widget(self.scroll)
        self.refresh()

    def refresh(self):
        self.grid.clear_widgets()
        s = session()
        try:
            events = list_events(s)
        finally:
            s.close()
        if not events:
            self.grid.add_widget(Label(
                text="No hay eventos. Pulsa «＋ Nuevo» para crear el primero.",
                color=(0.6, 0.6, 0.6, 1), font_size=sp(14)))
            return
        for e in events:
            self.grid.add_widget(EventCard(e, self._open_event))

    def _open_event(self, event):
        open_event_detail(self, event.id, self.refresh)


# ---------------------------------------------------------------------------
# Formularios y visores
# ---------------------------------------------------------------------------

def open_entry_form(parent, section_key, entry_id, on_done):
    s = session()
    entry = s.get(MediaEntry, entry_id) if entry_id else None
    if entry:
        data = {k: getattr(entry, k) for k in
                ("title", "description", "icon", "image_file", "video_file",
                 "link", "phone", "email", "ref_id")}
        s.close()
    else:
        data = {"title": "", "description": "", "icon": "📄",
                "image_file": "", "video_file": "", "link": "",
                "phone": "", "email": "", "ref_id": ""}
        s.close()

    f_title = field("Título *", data["title"])
    f_icon = field("Icono (emoji)", data["icon"])
    f_desc = field("Descripción", data["description"], multiline=True)
    f_link = field("Enlace (https://…)", data["link"])
    f_phone = field("Teléfono", data["phone"])
    f_email = field("Gmail / correo", data["email"])
    f_ref = field("ID", data["ref_id"])

    state = {"image": data["image_file"], "video": data["video_file"],
             "image_src": "", "video_src": ""}
    f_image = field("Imagen", media_abs_path(data["image_file"]).name
                    if media_abs_path(data["image_file"]) else "— sin imagen —")
    f_video = field("Vídeo", media_abs_path(data["video_file"]).name
                    if media_abs_path(data["video_file"]) else "— sin vídeo —")
    f_image.field.readonly = True
    f_video.field.readonly = True

    btn_img = Button(text="Elegir imagen…", size_hint_y=None, height=dp(38))
    btn_vid = Button(text="Elegir vídeo…", size_hint_y=None, height=dp(38))

    def pick(kind):
        exts = IMAGE_EXTS if kind == "image" else VIDEO_EXTS
        def on_pick(path, _exts=exts, _kind=kind):
            if not path:
                return
            stored = import_media_file(path)
            if stored:
                state[_kind] = stored
                state[_kind + "_src"] = ""
                fld = f_image if _kind == "image" else f_video
                fld.field.text = Path(path).name
        open_file_chooser(parent, "Elegir " + ("imagen" if kind == "image" else "vídeo"),
                          list(exts), on_pick)

    btn_img.bind(on_press=lambda *_: pick("image"))
    btn_vid.bind(on_press=lambda *_: pick("video"))

    content = [f_title, f_icon, f_desc, f_image, btn_img, f_video, btn_vid,
               f_link, f_phone, f_email, f_ref]

    def save(*_):
        s = session()
        try:
            if entry_id:
                e = s.get(MediaEntry, entry_id)
                update_entry(s, e, f_title.field.text, f_desc.field.text,
                             f_icon.field.text, state["image"], state["video"],
                             f_link.field.text, f_phone.field.text,
                             f_email.field.text, f_ref.field.text)
            else:
                create_entry(s, section_key, f_title.field.text, f_desc.field.text,
                             f_icon.field.text, state["image"], state["video"],
                             f_link.field.text, f_phone.field.text,
                             f_email.field.text, f_ref.field.text)
        finally:
            s.close()
        pop.dismiss()
        on_done()

    btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    b_cancel = Button(text="Cancelar")
    b_cancel.bind(on_press=lambda *_: pop.dismiss())
    b_save = Button(text="Guardar", background_color=get_color_from_hex("#0067c0"))
    b_save.bind(on_press=save)
    btn_row.add_widget(b_cancel)
    btn_row.add_widget(b_save)
    content.append(btn_row)

    pop = make_popup("Nueva entrada" if not entry_id else "Editar entrada", content)
    pop.open()


def open_file_chooser(parent, title, extensions, on_pick):
    """Explorador de archivos para elegir imagen/vídeo del almacenamiento."""
    root = "/storage/emulated/0"
    if not Path(root).exists():
        root = str(Path.home())
    pattern = " ".join("*" + e for e in extensions)
    chooser = FileChooserListView(path=root, filters=[("Media", pattern)],
                                  size_hint=(1, 1))
    content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(10))
    content.add_widget(Label(text=title, font_size=sp(16), bold=True,
                             size_hint_y=None, height=dp(28)))
    content.add_widget(chooser)
    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    b_cancel = Button(text="Cancelar")
    b_ok = Button(text="Elegir", background_color=get_color_from_hex("#0067c0"))
    pop = Popup(title="", content=content, size_hint=(0.95, 0.8))
    b_cancel.bind(on_press=lambda *_: pop.dismiss())

    def ok(*_):
        sel = chooser.selection
        if sel:
            pop.dismiss()
            on_pick(sel[0])
    b_ok.bind(on_press=ok)
    row.add_widget(b_cancel)
    row.add_widget(b_ok)
    content.add_widget(row)
    pop.open()


def open_media_viewer(parent, entry_id, on_done):
    s = session()
    entry = s.get(MediaEntry, entry_id)
    if not entry:
        s.close()
        return
    data = {k: getattr(entry, k) for k in
            ("id", "section", "title", "description", "icon",
             "image_file", "video_file", "link", "phone", "email", "ref_id")}
    s.close()

    content = BoxLayout(orientation="vertical", spacing=dp(8))
    head = Label(text=f"{data['icon']}  {data['title']}", font_size=sp(18), bold=True)
    content.add_widget(head)

    img = media_abs_path(data["image_file"])
    vid = media_abs_path(data["video_file"])

    media_area = BoxLayout(size_hint_y=None, height=dp(300))
    if vid and HAS_VIDEO:
        video = Video(source=str(vid), state="stop", options={"eos": "loop"})
        media_area.add_widget(video)
        btn_play = Button(text="▶ Reproducir", size_hint_y=None, height=dp(40),
                          background_color=get_color_from_hex("#0067c0"))
        def toggle(v=video, b=btn_play):
            if v.state == "play":
                v.state = "stop"
                b.text = "▶ Reproducir"
            else:
                v.state = "play"
                b.text = "⏸ Pausar"
        btn_play.bind(on_press=lambda *_: toggle())
        content.add_widget(media_area)
        content.add_widget(btn_play)
    elif img:
        media_area.add_widget(Image(source=str(img), allow_stretch=True,
                                    keep_ratio=False))
        content.add_widget(media_area)
    else:
        media_area.add_widget(Label(text=data["icon"], font_size=sp(80)))
        content.add_widget(media_area)

    if vid and not HAS_VIDEO:
        content.add_widget(Label(text="(Vídeo: formato no soportado en este dispositivo)",
                                 color=(1, 0.6, 0.6, 1), font_size=sp(12)))

    if data["description"]:
        content.add_widget(Label(text=data["description"], font_size=sp(13),
                                 color=(0.8, 0.8, 0.8, 1)))
    contact = []
    if data["ref_id"]:
        contact.append(f"ID: {data['ref_id']}")
    if data["phone"]:
        contact.append(f"📞 {data['phone']}")
    if data["email"]:
        contact.append(f"✉ {data['email']}")
    if contact:
        content.add_widget(Label(text="   ·   ".join(contact), font_size=sp(12),
                                 color=(0.55, 0.75, 1, 1)))

    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
    if data["link"]:
        b_link = Button(text="🔗 Abrir enlace")
        b_link.bind(on_press=lambda *_: webbrowser.open(data["link"]))
        row.add_widget(b_link)
    b_edit = Button(text="✎ Editar")
    b_edit.bind(on_press=lambda *_: (pop.dismiss(), open_entry_form(
        parent, data["section"], data["id"], on_done)))
    b_del = Button(text="🗑 Eliminar", background_color=get_color_from_hex("#c42b1c"))
    b_del.bind(on_press=lambda *_: confirm_delete_entry(parent, data["id"], on_done))
    b_close = Button(text="Cerrar")
    b_close.bind(on_press=lambda *_: pop.dismiss())
    for b in (b_edit, b_del, b_close):
        row.add_widget(b)
    content.add_widget(row)

    pop = Popup(title="", content=content, size_hint=(0.94, 0.85))
    b_close.bind(on_press=lambda *_: pop.dismiss())
    pop.open()
    # fix: b_close ya enlazado dos veces; segundo binding duplica dismiss (inofensivo)


def confirm_delete_entry(parent, entry_id, on_done):
    content = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(12))
    content.add_widget(Label(text="¿Eliminar esta entrada y sus archivos?",
                             font_size=sp(14)))
    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    b_no = Button(text="Cancelar")
    b_yes = Button(text="Eliminar", background_color=get_color_from_hex("#c42b1c"))
    pop = Popup(title="Confirmar", content=content, size_hint=(0.7, None),
                size=(None, dp(160)))
    b_no.bind(on_press=lambda *_: pop.dismiss())

    def yes(*_):
        s = session()
        try:
            e = s.get(MediaEntry, entry_id)
            if e:
                delete_entry(s, e)
        finally:
            s.close()
        pop.dismiss()
        on_done()
    b_yes.bind(on_press=yes)
    row.add_widget(b_no)
    row.add_widget(b_yes)
    content.add_widget(row)
    pop.open()


def open_event_form(parent, event_id, on_done):
    s = session()
    ev = s.get(Event, event_id) if event_id else None
    data = {}
    if ev:
        data = {k: getattr(ev, k) for k in
                ("title", "description", "start_at", "end_at", "location",
                 "is_online", "max_capacity", "status")}
    s.close()

    f_title = field("Título *", data.get("title", ""))
    f_desc = field("Descripción", data.get("description", ""), multiline=True)
    f_start = field("Inicio (AAAA-MM-DD HH:MM)",
                    data["start_at"].strftime("%Y-%m-%d %H:%M") if ev else "")
    f_end = field("Fin (AAAA-MM-DD HH:MM)",
                  data["end_at"].strftime("%Y-%m-%d %H:%M") if ev else "")
    f_loc = field("Ubicación / enlace", data.get("location", ""))
    f_cap = field("Aforo máximo (0 = sin límite)", str(data.get("max_capacity") or 0))
    # Estado: etiqueta + spinner (no usar field() porque tiene alto fijo)
    f_status = BoxLayout(orientation="vertical", size_hint_y=None,
                         height=dp(58), spacing=dp(2))
    f_status.add_widget(Label(text="Estado", font_size=sp(12),
                              color=(0.7, 0.7, 0.7, 1), size_hint_y=None,
                              height=dp(16), halign="left"))
    spinner = Spinner(text=data.get("status", EventStatus.PUBLISHED),
                      values=EventStatus.ALL, size_hint_y=None, height=dp(40))
    f_status.add_widget(spinner)
    online_row = BoxLayout(size_hint_y=None, height=dp(36))
    online_row.add_widget(Label(text="Evento online", size_hint_x=0.7))
    chk = CheckBox(active=bool(data.get("is_online", False)), size_hint_x=0.3)
    online_row.add_widget(chk)

    content = [f_title, f_desc, f_start, f_end, f_loc, f_cap, f_status, online_row]

    def save(*_):
        start = parse_dt(f_start.field.text)
        end = parse_dt(f_end.field.text)
        try:
            cap = int(f_cap.field.text or 0)
        except ValueError:
            cap = 0
        if not start or not end:
            return  # fechas inválidas: no guardar
        s = session()
        try:
            if event_id:
                e = s.get(Event, event_id)
                update_event(s, e, f_title.field.text, f_desc.field.text,
                             start, end, f_loc.field.text, chk.active, cap,
                             spinner.text)
            else:
                create_event(s, f_title.field.text, f_desc.field.text,
                             start, end, f_loc.field.text, chk.active, cap,
                             spinner.text)
        finally:
            s.close()
        pop.dismiss()
        on_done()

    btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(10))
    b_cancel = Button(text="Cancelar")
    b_cancel.bind(on_press=lambda *_: pop.dismiss())
    b_save = Button(text="Guardar", background_color=get_color_from_hex("#0067c0"))
    b_save.bind(on_press=save)
    btn_row.add_widget(b_cancel)
    btn_row.add_widget(b_save)
    content.append(btn_row)
    pop = make_popup("Nuevo evento" if not event_id else "Editar evento", content)
    pop.open()


def open_event_detail(parent, event_id, on_done):
    s = session()
    ev = get_event(s, event_id)
    if not ev:
        s.close()
        return
    data = {
        "title": ev.title, "description": ev.description,
        "start": ev.start_at.strftime("%d/%m/%Y %H:%M"),
        "end": ev.end_at.strftime("%d/%m/%Y %H:%M"),
        "location": "Online" if ev.is_online else (ev.location or "—"),
        "status": ev.status, "capacity": ev.max_capacity,
        "confirmed": ev.confirmed_count, "checked": ev.checked_in_count,
        "attendees": [(a.person.full_name, a.role, a.status, a.checked_in)
                      for a in ev.attendances],
        "id": ev.id,
    }
    s.close()

    content = BoxLayout(orientation="vertical", spacing=dp(8))
    content.add_widget(Label(text=data["title"], font_size=sp(18), bold=True))
    content.add_widget(Label(text=f"{data['start']} → {data['end']}", font_size=sp(12),
                             color=(0.75, 0.75, 0.75, 1)))
    content.add_widget(Label(text=f"📍 {data['location']}   ·   Estado: {data['status']}",
                             font_size=sp(12), color=(0.75, 0.75, 0.75, 1)))
    if data["capacity"]:
        pct = min(100, int(100 * data["confirmed"] / data["capacity"]))
        content.add_widget(Label(
            text=f"Aforo: {data['confirmed']}/{data['capacity']} ({pct}%)   ·   "
                 f"Check-in: {data['checked']}", font_size=sp(12)))
    if data["description"]:
        content.add_widget(Label(text=data["description"], font_size=sp(13),
                                 color=(0.8, 0.8, 0.8, 1)))
    if data["attendees"]:
        att = Label(text="\n".join(
            f"• {n} — {r} ({st}){' ✔' if ck else ''}"
            for n, r, st, ck in data["attendees"]),
            font_size=sp(12), color=(0.8, 0.8, 0.8, 1), halign="left",
            valign="top", size_hint_y=None)
        att.bind(texture_size=att.setter("height"))
        sv = ScrollView(size_hint=(1, None), height=dp(160), do_scroll_x=False)
        inner = BoxLayout(size_hint_y=None, orientation="vertical", spacing=dp(4))
        inner.bind(minimum_height=inner.setter("height"))
        inner.add_widget(att)
        sv.add_widget(inner)
        content.add_widget(sv)

    row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
    b_edit = Button(text="✎ Editar")
    b_edit.bind(on_press=lambda *_: (pop.dismiss(), open_event_form(
        parent, data["id"], on_done)))
    b_del = Button(text="🗑 Eliminar", background_color=get_color_from_hex("#c42b1c"))
    def del_ev(*_):
        s = session()
        try:
            e = s.get(Event, data["id"])
            if e:
                delete_event(s, e)
        finally:
            s.close()
        pop.dismiss()
        on_done()
    b_del.bind(on_press=del_ev)
    b_close = Button(text="Cerrar")
    b_close.bind(on_press=lambda *_: pop.dismiss())
    for b in (b_edit, b_del, b_close):
        row.add_widget(b)
    content.add_widget(row)

    pop = Popup(title="", content=content, size_hint=(0.94, 0.85))
    pop.open()


# ---------------------------------------------------------------------------
# App principal
# ---------------------------------------------------------------------------

class GestorApp(App):
    title = "Gestor Móvil"

    def build(self):
        Window.clearcolor = get_color_from_hex(BG)
        root = BoxLayout(orientation="vertical")

        # Barra de navegación
        nav = BoxLayout(size_hint_y=None, height=dp(48), padding=[dp(6), dp(4)])
        rounded_bg(nav, "#252526", 0)
        self.screens = {}
        for key, label in (("agencia", "🏢 Agencia"),
                           ("capacitacion", "🎓 Capacitación"),
                           ("eventos", "📅 Eventos")):
            b = Button(text=label, font_size=sp(13), background_color=(0, 0, 0, 0))
            b.bind(on_press=lambda *_k, k=key: self._show(k))
            b.section_key = key
            nav.add_widget(b)
            self.nav_buttons = getattr(self, "nav_buttons", []) + [b]
        root.add_widget(nav)

        # Contenedor de pantallas
        self.container = BoxLayout()
        root.add_widget(self.container)

        Clock.schedule_once(self._build_screens, 0.1)
        return root

    def _build_screens(self, _dt):
        self.screens["agencia"] = MediaSectionScreen("agencia")
        self.screens["capacitacion"] = MediaSectionScreen("capacitacion")
        self.screens["eventos"] = EventsScreen()
        self._show("agencia")

    def _show(self, key):
        for k, scr in self.screens.items():
            if scr.parent:
                self.container.remove_widget(scr)
        self.container.add_widget(self.screens[key])
        scr = self.screens[key]
        if hasattr(scr, "refresh"):
            scr.refresh()
        # resaltar botón activo
        for b in getattr(self, "nav_buttons", []):
            b.background_color = get_color_from_hex(ACCENTS.get(b.section_key, "#0067c0")) \
                if b.section_key == key else (0, 0, 0, 0)

    def on_start(self):
        init_db()
        seed_events()
        # Permisos de almacenamiento en Android
        try:
            from android.permissions import Permission, request_permissions
            request_permissions([
                Permission.READ_EXTERNAL_STORAGE,
                Permission.WRITE_EXTERNAL_STORAGE,
                Permission.READ_MEDIA_IMAGES,
                Permission.READ_MEDIA_VIDEO,
            ])
        except Exception:  # noqa: BLE001
            pass  # en escritorio no aplica


if __name__ == "__main__":
    GestorApp().run()
