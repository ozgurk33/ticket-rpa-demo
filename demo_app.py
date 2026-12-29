import ctypes
import json
from datetime import datetime
from pathlib import Path

import clr

clr.AddReference("System.Windows.Forms")
clr.AddReference("System.Drawing")

from System import IntPtr
from System.Drawing import (
    Color, ColorTranslator, ContentAlignment, Font, FontStyle, Graphics, Size,
)
from System.Threading import ApartmentState, Thread, ThreadStart
from System.Windows.Forms import (
    AnchorStyles, Application, BorderStyle, Button, ColumnHeaderStyle, ColumnStyle,
    ComboBox, ComboBoxStyle, Cursors, DialogResult, DockStyle, FlatStyle, Form,
    FormBorderStyle, FormStartPosition, ImageList, Label, ListView, ListViewItem,
    Padding, Panel, RowStyle, Screen, ScrollBars, SizeType, SystemInformation,
    TableLayoutPanel, TextBox, View,
)

from project_files import data_path

TICKETS_FILE = Path(__file__).with_name("sample_tickets.json")
PEOPLE_FILE = data_path("people.json")

OPEN = "Açık"
IN_PROGRESS = "İşlemde"
ROUTED = "Yönlendirildi"
CLOSED = "Kapalı"
STATUSES = [OPEN, IN_PROGRESS, ROUTED, CLOSED]

NAVY = "#1F2A44"
BLUE = "#2563EB"
GREEN = "#15803D"
GRAY = "#64748B"
DARK = "#1E293B"
BACKGROUND = "#EEF2F7"
WHITE = "#FFFFFF"
RED = "#B91C1C"
STATUS_COLORS = {OPEN: "#C2410C", IN_PROGRESS: BLUE, ROUTED: "#7E22CE", CLOSED: GREEN}


class TicketStore:
    def __init__(self, tickets_file, people_file):
        people = json.loads(Path(people_file).read_text(encoding="utf-8"))
        self.people = {person["name"]: person["expertise"] for person in people}
        self.tickets = {}
        for ticket in json.loads(Path(tickets_file).read_text(encoding="utf-8")):
            self._add(**ticket)

    def _add(self, number, date, requester, priority, subject, text):
        self.tickets[number] = {
            "number": number, "date": date, "requester": requester, "priority": priority,
            "subject": subject, "text": text, "status": OPEN, "assignee": "",
            "history": [f"{date}  Talep açıldı"],
        }

    def create(self, requester, subject, text):
        if not (requester.strip() and subject.strip() and text.strip()):
            raise ValueError("Yeni talep için bütün alanları doldurun.")
        number = max(self.tickets) + 1
        self._add(number, now_text(), requester.strip(), "Normal", subject.strip(), text.strip())
        return number

    def take(self, number):
        ticket = self.tickets[number]
        if ticket["status"] not in (OPEN, ROUTED):
            raise ValueError(f"{number} numaralı talep zaten {to_lower(ticket['status'])}.")
        self._change_status(ticket, IN_PROGRESS, "Talebe alındı")

    def route(self, number, person):
        ticket = self.tickets[number]
        if ticket["status"] == CLOSED:
            raise ValueError(f"{number} numaralı talep kapalı, yönlendirilemez.")
        if person not in self.people:
            raise ValueError("Yönlendirmek için önce kişi seçin.")
        ticket["assignee"] = person
        self._change_status(ticket, ROUTED, f"Yönlendirildi: {person} ({self.people[person]})")

    def close(self, number, message):
        ticket = self.tickets[number]
        if ticket["status"] != IN_PROGRESS:
            raise ValueError("Kapatmadan önce talebin talebe alınması gerekir.")
        if not message.strip():
            raise ValueError("Kapatmadan önce mesaj yazın.")
        self._change_status(ticket, CLOSED, f"Kapatıldı: {message.strip()}")

    def _change_status(self, ticket, status, description):
        ticket["status"] = status
        ticket["history"].append(f"{now_text()}  {description}")

    def count(self, status):
        return sum(1 for ticket in self.tickets.values() if ticket["status"] == status)

    def search(self, query, status):
        query = to_lower(query.strip())
        results = []
        for ticket in self.tickets.values():
            haystack = to_lower(f"{ticket['number']} {ticket['subject']} {ticket['requester']} {ticket['text']}")
            if query in haystack and status in ("Tümü", ticket["status"]):
                results.append(ticket)
        return sorted(results, key=lambda ticket: ticket["number"], reverse=True)


def now_text():
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def to_lower(text):
    return text.replace("I", "ı").replace("İ", "i").lower()


SCALE = 1.0


def px(amount):
    return int(round(amount * SCALE))


def color(code):
    return ColorTranslator.FromHtml(code)


def font(size, bold=False):
    return Font("Segoe UI", float(size), FontStyle.Bold if bold else FontStyle.Regular)


def make_label(name, text, size=9, bold=False, text_color=DARK):
    e = Label()
    e.Name = name
    e.Text = text
    e.Font = font(size, bold)
    e.ForeColor = color(text_color)
    e.AutoSize = True
    e.UseMnemonic = False
    e.Margin = Padding(0, px(4), 0, px(2))
    return e


def make_button(name, text, background, on_click):
    d = Button()
    d.Name = name
    d.Text = text
    d.Font = font(9, bold=True)
    d.FlatStyle = FlatStyle.Flat
    d.FlatAppearance.BorderSize = 0
    d.Cursor = Cursors.Hand
    d.Dock = DockStyle.Fill
    d.Margin = Padding(px(4), 0, 0, 0)
    d.Tag = background
    d.Click += on_click
    set_enabled(d, True)
    return d


def set_enabled(d, enabled):
    d.Enabled = enabled
    d.BackColor = color(str(d.Tag)) if enabled else color("#CBD5E1")
    d.ForeColor = Color.White


def make_text_box(name, multiline=False, read_only=False):
    k = TextBox()
    k.Name = name
    k.Font = font(9.5)
    k.BorderStyle = BorderStyle.FixedSingle
    k.Dock = DockStyle.Fill
    k.Margin = Padding(0) if multiline else Padding(0, px(3), 0, 0)
    k.Multiline = multiline
    k.ReadOnly = read_only
    if read_only:
        k.BackColor = color("#F8FAFC")
        if multiline:
            k.ScrollBars = ScrollBars.Vertical
    return k


def make_combo_box(name, options):
    c = ComboBox()
    c.Name = name
    c.Font = font(9.5)
    c.DropDownStyle = ComboBoxStyle.DropDownList
    c.Dock = DockStyle.Fill
    c.Margin = Padding(0, px(3), 0, 0)
    for s in options:
        c.Items.Add(s)
    return c


def make_list_view(name, columns, stretch_index):
    l = ListView()
    l.Name = name
    l.View = View.Details
    l.FullRowSelect = True
    l.MultiSelect = False
    l.HideSelection = False
    l.HeaderStyle = ColumnHeaderStyle.Nonclickable
    l.BorderStyle = BorderStyle.FixedSingle
    l.Font = font(9.5)
    l.Dock = DockStyle.Fill
    l.Margin = Padding(0, px(10), 0, 0)
    row_height = ImageList()
    row_height.ImageSize = Size(1, px(25))
    l.SmallImageList = row_height
    for title, width in columns:
        l.Columns.Add(title, px(width))
    fixed_width = sum(px(g) for index, (_, g) in enumerate(columns) if index != stretch_index)

    def resize_column(sender, event):
        free_width = l.Width - fixed_width - SystemInformation.VerticalScrollBarWidth - px(6)
        l.Columns[stretch_index].Width = max(free_width, px(120))

    l.Resize += resize_column
    return l


def make_grid(columns, rows, background=WHITE):
    t = TableLayoutPanel()
    t.Dock = DockStyle.Fill
    t.BackColor = color(background)
    t.Margin = Padding(0)
    t.ColumnCount = len(columns)
    t.RowCount = len(rows)
    for s in columns:
        t.ColumnStyles.Add(ColumnStyle(*_measure(s)))
    for s in rows:
        t.RowStyles.Add(RowStyle(*_measure(s)))
    return t


def _measure(value):
    if value == "auto":
        return SizeType.AutoSize, 0.0
    if isinstance(value, str):
        return SizeType.Percent, float(value.rstrip("%"))
    return SizeType.Absolute, float(px(value))


class TicketWindow:
    def __init__(self, store):
        self.store = store
        self.selected_number = None
        self.refreshing = False

        self.form = Form()
        self.form.Name = "frmTicketSystem"
        self.form.Text = "Talep Yönetim Sistemi (Demo)"
        self.form.Font = font(9)
        self.form.BackColor = color(BACKGROUND)
        self.form.StartPosition = FormStartPosition.CenterScreen
        area = Screen.PrimaryScreen.WorkingArea
        self.form.Size = Size(min(px(1400), area.Width), min(px(780), area.Height))
        self.form.MinimumSize = Size(min(px(1200), area.Width), min(px(640), area.Height))

        body = make_grid(["38%", "62%"], ["100%"], BACKGROUND)
        body.Padding = Padding(px(12), px(12), px(12), px(14))
        body.Controls.Add(self._list_card(), 0, 0)
        body.Controls.Add(self._ticket_section(), 1, 0)

        main_grid = make_grid(["100%"], [56, 76, "100%"], BACKGROUND)
        main_grid.Controls.Add(self._top_bar(), 0, 0)
        main_grid.Controls.Add(self._counters(), 0, 1)
        main_grid.Controls.Add(body, 0, 2)
        self.form.Controls.Add(main_grid)

        self.refresh_list()
        self.show_ticket()

    def _top_bar(self):
        bar = make_grid(["100%", "auto", 124], ["100%"], NAVY)
        bar.Padding = Padding(px(20), px(12), px(18), px(12))
        title = make_label("lblTitle", "Talep Yönetim Sistemi", 14, True, WHITE)
        title.Anchor = AnchorStyles.Left
        description = make_label("lblDescription", "Demo  |  Uydurma veriler", 9, False, "#CBD5E1")
        description.Anchor = AnchorStyles.Right
        new_button = make_button("btnNewTicket", "+ Yeni Talep", BLUE, self.open_new_ticket)
        new_button.Margin = Padding(px(14), 0, 0, 0)
        bar.Controls.Add(title, 0, 0)
        bar.Controls.Add(description, 1, 0)
        bar.Controls.Add(new_button, 2, 0)
        return bar

    def _counters(self):
        row = make_grid(["25%"] * 4, ["100%"], BACKGROUND)
        row.Padding = Padding(px(12), px(12), px(12), 0)
        self.counters = {}
        names = {OPEN: "lblCountOpen", IN_PROGRESS: "lblCountInProgress",
                 ROUTED: "lblCountRouted", CLOSED: "lblCountClosed"}
        for index, status in enumerate(STATUSES):
            card = make_grid([5, 64, "100%"], ["100%"])
            card.Margin = Padding(px(6), 0, px(6), 0)
            stripe = Panel()
            stripe.BackColor = color(STATUS_COLORS[status])
            stripe.Dock = DockStyle.Fill
            stripe.Margin = Padding(0)
            amount = make_label(names[status], "0", 19, True, STATUS_COLORS[status])
            amount.AutoSize = False
            amount.Dock = DockStyle.Fill
            amount.TextAlign = ContentAlignment.MiddleCenter
            caption = make_label(names[status] + "Title", status, 10, False, GRAY)
            caption.Anchor = AnchorStyles.Left
            card.Controls.Add(stripe, 0, 0)
            card.Controls.Add(amount, 1, 0)
            card.Controls.Add(caption, 2, 0)
            row.Controls.Add(card, index, 0)
            self.counters[status] = amount
        return row

    def _list_card(self):
        self.txt_search = make_text_box("txtSearch")
        self.txt_search.TextChanged += self.filter_changed
        self.cmb_status = make_combo_box("cmbStatusFilter", ["Tümü"] + STATUSES)
        self.cmb_status.Margin = Padding(px(8), px(3), 0, 0)
        self.cmb_status.SelectedIndex = 0
        self.cmb_status.SelectedIndexChanged += self.filter_changed
        search_label = make_label("lblSearch", "Ara", 9, False, GRAY)
        search_label.Margin = Padding(0, px(7), 0, 0)
        top = make_grid([34, "100%", 122], ["100%"])
        top.Controls.Add(search_label, 0, 0)
        top.Controls.Add(self.txt_search, 1, 0)
        top.Controls.Add(self.cmb_status, 2, 0)

        self.ticket_list = make_list_view("lstTickets", [
            ("No", 48), ("Konu", 170), ("Durum", 94), ("Atanan", 90)], stretch_index=1)
        self.ticket_list.SelectedIndexChanged += self.selection_changed

        card = make_grid(["100%"], [30, "100%"])
        card.Margin = Padding(px(6), 0, px(6), 0)
        card.Padding = Padding(px(14))
        card.Controls.Add(top, 0, 0)
        card.Controls.Add(self.ticket_list, 0, 1)
        return card

    def _ticket_section(self):
        middle = make_grid(["57%", "43%"], ["100%"], BACKGROUND)
        middle.Controls.Add(self._ticket_card(), 0, 0)
        middle.Controls.Add(self._info_card(), 1, 0)
        section = make_grid(["100%"], [42, "100%", 112], BACKGROUND)
        section.Margin = Padding(px(6), 0, px(6), 0)
        section.Controls.Add(self._buttons(), 0, 0)
        section.Controls.Add(middle, 0, 1)
        section.Controls.Add(self._message_section(), 0, 2)
        return section

    def _buttons(self):
        self.btn_take = make_button("btnTakeTicket", "Talebe Alındı", BLUE, self.take)
        self.btn_take.Margin = Padding(0)
        self.cmb_person = make_combo_box("cmbPerson", self.store.people)
        self.cmb_person.Font = font(10.5)
        self.cmb_person.Dock = getattr(DockStyle, "None")
        self.cmb_person.Anchor = AnchorStyles.Left | AnchorStyles.Right
        self.btn_route = make_button("btnRoute", "Yönlendir", STATUS_COLORS[ROUTED], self.route)
        self.btn_close = make_button("btnCloseTicket", "Talebi Kapat", GREEN, self.close)
        self.btn_close.Margin = Padding(px(12), 0, 0, 0)
        row = make_grid([150, "100%", 210, 112, 142], ["100%"], BACKGROUND)
        row.Controls.Add(self.btn_take, 0, 0)
        row.Controls.Add(self.cmb_person, 2, 0)
        row.Controls.Add(self.btn_route, 3, 0)
        row.Controls.Add(self.btn_close, 4, 0)
        return row

    def _ticket_card(self):
        self.lbl_subject = make_label("lblSubject", "", 14, True)
        self.txt_text = make_text_box("txtTicketText", multiline=True, read_only=True)
        self.txt_text.Font = font(11.5)
        self.txt_text.Margin = Padding(0, px(6), 0, 0)
        card = make_grid(["100%"], ["auto", "auto", "100%"])
        card.Margin = Padding(0, px(12), px(6), px(12))
        card.Padding = Padding(px(16), px(8), px(16), px(16))
        card.Controls.Add(make_label("lblTicketTitle", "Talep", 9, True, GRAY), 0, 0)
        card.Controls.Add(self.lbl_subject, 0, 1)
        card.Controls.Add(self.txt_text, 0, 2)
        return card

    def _info_card(self):
        self.info = {}
        rows = [("Talep no", "lblTicketNumber"), ("Talep eden", "lblRequester"), ("Tarih", "lblDate"),
                ("Öncelik", "lblPriority"), ("Durum", "lblStatus"), ("Atanan", "lblAssignee")]
        card = make_grid([84, "100%"], ["auto"] * (len(rows) + 2) + ["100%"])
        card.Margin = Padding(px(6), px(12), 0, px(12))
        card.Padding = Padding(px(16), px(8), px(16), px(16))
        title = make_label("lblInfoTitle", "Talep bilgileri", 9, True, GRAY)
        card.Controls.Add(title, 0, 0)
        card.SetColumnSpan(title, 2)
        for index, (caption, name) in enumerate(rows, start=1):
            self.info[name] = make_label(name, "", 9.5, True)
            card.Controls.Add(make_label(name + "Title", caption, 9.5, False, GRAY), 0, index)
            card.Controls.Add(self.info[name], 1, index)
        history_title = make_label("lblHistoryTitle", "İşlem geçmişi", 9, True, GRAY)
        history_title.Margin = Padding(0, px(10), 0, px(4))
        self.txt_history = make_text_box("txtHistory", multiline=True, read_only=True)
        card.Controls.Add(history_title, 0, len(rows) + 1)
        card.SetColumnSpan(history_title, 2)
        card.Controls.Add(self.txt_history, 0, len(rows) + 2)
        card.SetColumnSpan(self.txt_history, 2)
        return card

    def _message_section(self):
        self.txt_message = make_text_box("txtMessage", multiline=True)
        self.txt_message.Font = font(10.5)
        message = make_grid(["100%"], ["auto", "100%"])
        message.Margin = Padding(0, 0, px(6), 0)
        message.Padding = Padding(px(16), px(4), px(16), px(12))
        message.Controls.Add(make_label("lblMessageTitle", "Mesaj", 9, True, GRAY), 0, 0)
        message.Controls.Add(self.txt_message, 0, 1)

        self.lbl_result = make_label("lblResult", "Hazır", 10, True, GRAY)
        self.lbl_result.AutoSize = False
        self.lbl_result.Dock = DockStyle.Fill
        self.lbl_result.TextAlign = ContentAlignment.MiddleLeft
        self.lbl_result.Margin = Padding(px(18), 0, 0, 0)

        bottom = make_grid(["66%", "34%"], ["100%"], BACKGROUND)
        bottom.Controls.Add(message, 0, 0)
        bottom.Controls.Add(self.lbl_result, 1, 0)
        return bottom

    def refresh_list(self):
        self.refreshing = True
        self.ticket_list.BeginUpdate()
        self.ticket_list.Items.Clear()
        for ticket in self.store.search(self.txt_search.Text, str(self.cmb_status.SelectedItem)):
            row = ListViewItem(str(ticket["number"]))
            row.UseItemStyleForSubItems = False
            row.SubItems.Add(ticket["subject"])
            row.SubItems.Add(ticket["status"])
            row.SubItems.Add(ticket["assignee"])
            row.SubItems[2].ForeColor = color(STATUS_COLORS[ticket["status"]])
            self.ticket_list.Items.Add(row)
            if ticket["number"] == self.selected_number:
                row.Selected = True
        self.ticket_list.EndUpdate()
        self.refreshing = False
        for status, amount in self.counters.items():
            amount.Text = str(self.store.count(status))

    def show_ticket(self):
        ticket = self.store.tickets.get(self.selected_number)
        status = ticket["status"] if ticket else None
        self.lbl_subject.Text = ticket["subject"] if ticket else "Listeden bir talep seçin"
        self.txt_text.Text = ticket["text"] if ticket else ""
        self.txt_history.Text = "\r\n".join(reversed(ticket["history"])) if ticket else ""
        self.info["lblTicketNumber"].Text = str(ticket["number"]) if ticket else "-"
        self.info["lblRequester"].Text = ticket["requester"] if ticket else "-"
        self.info["lblDate"].Text = ticket["date"] if ticket else "-"
        self.info["lblPriority"].Text = ticket["priority"] if ticket else "-"
        self.info["lblStatus"].Text = status or "-"
        self.info["lblStatus"].ForeColor = color(STATUS_COLORS.get(status, DARK))
        self.info["lblAssignee"].Text = (ticket["assignee"] if ticket else "") or "-"

        can_route = status in (OPEN, IN_PROGRESS, ROUTED)
        set_enabled(self.btn_take, status in (OPEN, ROUTED))
        set_enabled(self.btn_route, can_route)
        set_enabled(self.btn_close, status == IN_PROGRESS)
        self.cmb_person.Enabled = can_route
        self.txt_message.Enabled = status == IN_PROGRESS

    def clear_inputs(self):
        self.txt_message.Text = ""
        self.cmb_person.SelectedIndex = -1

    def show_result(self, text, text_color):
        self.lbl_result.Text = text
        self.lbl_result.ForeColor = color(text_color)

    def filter_changed(self, sender, event):
        self.refresh_list()

    def selection_changed(self, sender, event):
        if self.refreshing or self.ticket_list.SelectedItems.Count == 0:
            return
        self.selected_number = int(self.ticket_list.SelectedItems[0].Text)
        self.clear_inputs()
        self.show_result("Hazır", GRAY)
        self.show_ticket()

    def _run(self, action, success_message):
        try:
            action()
        except ValueError as error:
            self.show_result(str(error), RED)
            return
        self.show_result(success_message, GREEN)
        self.clear_inputs()
        self.refresh_list()
        self.show_ticket()

    def take(self, sender, event):
        number = self.selected_number
        self._run(lambda: self.store.take(number), f"{number} talebe alındı.")

    def route(self, sender, event):
        number = self.selected_number
        person = str(self.cmb_person.SelectedItem or "")
        self._run(lambda: self.store.route(number, person), f"{number} yönlendirildi: {person}")

    def close(self, sender, event):
        number, message = self.selected_number, self.txt_message.Text
        self._run(lambda: self.store.close(number, message), f"{number} kapatıldı.")

    def open_new_ticket(self, sender, event):
        dialog = NewTicketDialog(self.store)
        if dialog.form.ShowDialog(self.form) == DialogResult.OK:
            self.selected_number = dialog.new_number
            self.show_result(f"{dialog.new_number} oluşturuldu.", GREEN)
            self.clear_inputs()
            self.refresh_list()
            self.show_ticket()
        dialog.form.Dispose()


class NewTicketDialog:
    def __init__(self, store):
        self.store = store
        self.new_number = None
        self.form = Form()
        self.form.Name = "frmNewTicket"
        self.form.Text = "Yeni Talep"
        self.form.Font = font(9)
        self.form.BackColor = color(WHITE)
        self.form.ClientSize = Size(px(460), px(390))
        self.form.FormBorderStyle = FormBorderStyle.FixedDialog
        self.form.MaximizeBox = False
        self.form.MinimizeBox = False
        self.form.ShowInTaskbar = False
        self.form.StartPosition = FormStartPosition.CenterParent

        self.txt_requester = make_text_box("txtNewRequester")
        self.txt_subject = make_text_box("txtNewSubject")
        self.txt_text = make_text_box("txtNewText", multiline=True)
        self.lbl_error = make_label("lblNewError", " ", 9, False, RED)

        buttons = make_grid(["50%", "50%"], ["100%"])
        cancel = make_button("btnNewCancel", "Vazgeç", GRAY, self.cancel)
        cancel.Margin = Padding(0, 0, px(4), 0)
        buttons.Controls.Add(cancel, 0, 0)
        buttons.Controls.Add(make_button("btnNewSave", "Kaydet", GREEN, self.save), 1, 0)
        self.form.CancelButton = cancel

        card = make_grid(["100%"], ["auto", 32, "auto", 32, "auto", "100%", "auto", 36])
        card.Padding = Padding(px(18), px(10), px(18), px(16))
        controls = [
            make_label("lblNewRequester", "Talep eden", 9, True, GRAY), self.txt_requester,
            make_label("lblNewSubject", "Konu", 9, True, GRAY), self.txt_subject,
            make_label("lblNewText", "Talep metni", 9, True, GRAY), self.txt_text,
            self.lbl_error, buttons,
        ]
        for row, control in enumerate(controls):
            card.Controls.Add(control, 0, row)
        self.form.Controls.Add(card)

    def save(self, sender, event):
        try:
            self.new_number = self.store.create(self.txt_requester.Text, self.txt_subject.Text, self.txt_text.Text)
        except ValueError as error:
            self.lbl_error.Text = str(error)
            return
        self.form.DialogResult = DialogResult.OK

    def cancel(self, sender, event):
        self.form.DialogResult = DialogResult.Cancel


def start_app():
    global SCALE
    screen = Graphics.FromHwnd(IntPtr.Zero)
    SCALE = screen.DpiX / 96
    screen.Dispose()
    Application.EnableVisualStyles()
    Application.Run(TicketWindow(TicketStore(TICKETS_FILE, PEOPLE_FILE)).form)


if __name__ == "__main__":
    for required_file in (TICKETS_FILE, PEOPLE_FILE):
        if not required_file.exists():
            raise SystemExit(f"{required_file.name} not found. Put it next to demo_app.py.")
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass

    ui_thread = Thread(ThreadStart(start_app))
    ui_thread.SetApartmentState(ApartmentState.STA)
    ui_thread.Start()
    ui_thread.Join()
