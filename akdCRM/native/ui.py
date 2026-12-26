#!/usr/bin/python3
"""GTK presentation bridge only; all persistence and CRM rules are in worker.akdl."""
import concurrent.futures
import pathlib
import subprocess
import os
import time
import re
from datetime import datetime, timezone

os.environ.setdefault("GTK_THEME", "Adwaita")
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORKER = ROOT / "akdcrm-worker"
STAGES = ("Lead", "Qualified", "Proposal", "Won", "Lost")
CSS = b"""
window {background: #eef2f7; color: #172840;}
headerbar {background: #142b48; color: white; border: 0; box-shadow: none;}
headerbar label, headerbar .title, headerbar .subtitle {color: #ffffff;} headerbar button {background:#214365; color:white;}
.card {background: #ffffff; border-radius: 12px; border: 1px solid #dae3ed; padding: 16px;}
.metric {font-size: 27px; font-weight: bold; color:#17375a;}
.muted {color:#5a6e83; font-size:12px;}
.page-title {font-size:24px; font-weight:bold;}
button {border-radius:7px; padding:8px; background:#e8eef7; color:#16314c; border:1px solid #d9e2ec;}
button.primary {background:#176c8a; color:white; font-weight:bold;}
entry {background:white; color:#192b41; border-radius:6px; border:1px solid #bacddd;}
notebook, notebook > stack {background:#f5f8fc; color:#172840;}
notebook header {background:#e4edf5;} notebook tab label {color:#23435f;}
notebook tab:checked {background:#fff; color:#17375a;}
treeview.view {background:white; color:#172840;}
treeview.view:selected {background:#277b9b;color:white;}
dialog {background:#f3f6fa;} dialog label {color:#16314c;}
combobox button {background:#fff; color:#123350;}
menu, menu menuitem, .menu {background:#ffffff; color:#16314c;}
menu menuitem label, .menu menuitem label {color:#16314c;}
menu menuitem:hover, menu menuitem:selected, .menu menuitem:hover {background:#195876;color:#ffffff;}
menu menuitem:hover label, menu menuitem:selected label, .menu menuitem:hover label {color:#ffffff;}
dialog headerbar label, dialog headerbar .title, dialog headerbar .subtitle {color:#ffffff;}
messagedialog, messagedialog label {background:#f3f6fa;color:#16314c;}
button:disabled {background:#e1e7ee;color:#65788b;}
.feedback {padding:10px; background:#e3eef7; color:#17375a; border-radius:7px;}
.feedback.success {background:#e1f5e9;color:#165a36;}
.feedback.error {background:#fce6e6;color:#982f2f;}

"""

def cnpj_digits(text):
    return re.sub("[^0-9]", "", text)[:14]


def format_cnpj(text):
    separators = {2: ".", 5: ".", 8: "/", 12: "-"}
    return "".join(separators.get(i, "") + digit for i, digit in enumerate(cnpj_digits(text)))


def mask_cnpj(entry, _param):
    raw = entry.get_text()
    formatted = format_cnpj(raw)
    if raw == formatted:
        return
    # GTK finishes moving the caret after notifying the text change.
    position = entry.get_position()
    if position >= len(raw) - 1:
        position = len(raw)
    cursor = len(format_cnpj(raw[:position]))
    entry.set_text(formatted)
    def restore_cursor():
        if entry.get_text() == formatted:
            entry.set_position(cursor)
    GLib.idle_add(restore_cursor)


def local_timestamp(value):
    if not value.strip():
        raise ValueError("Due date: Required.")
    try:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}", value):
            raise ValueError
        date = datetime.strptime(value, "%Y-%m-%d %H:%M")
        stamp = int(date.timestamp())
        if stamp <= 0 or datetime.fromtimestamp(stamp) != date:
            raise ValueError
        return stamp
    except (ValueError, OverflowError, OSError):
        raise ValueError("Due date: Enter a valid local date and time (YYYY-MM-DD HH:MM).") from None


def run_worker(*args):
    result = subprocess.run([str(WORKER), *map(str, args)], cwd=ROOT, capture_output=True,
                            text=True, timeout=12, shell=False)
    if result.returncode:
        raise RuntimeError(result.stdout.strip() or result.stderr.strip() or "Worker failed")
    return result.stdout.strip()

def pipeline_actions(stage):
    # Presentation state only; the worker validates every transition.
    return (0 <= stage <= 2, STAGES[stage + 1] if 0 <= stage <= 2 else None)

def show_money(cents):
    # Display only; weighted forecast and all accounting are computed by akdLang.
    value = int(cents)
    return "R$ " + format(value // 100, ",").replace(",", ".") + ",{:02d}".format(value % 100)

def rows(text):
    return [x.split("\t") for x in text.splitlines() if x]

def label(text, klass=None):
    w = Gtk.Label(label=text, xalign=0)
    if klass:
        w.get_style_context().add_class(klass)
    return w

def button(text, callback, primary=False):
    w = Gtk.Button(label=text)
    if primary:
        w.get_style_context().add_class("primary")
    w.connect("clicked", callback)
    return w

class CRM(Gtk.Window):
    def __init__(self):
        super().__init__(title="akdCRM")
        self.set_default_size(1220, 800)
        self.set_border_width(0)
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self.connect("destroy", self.close)
        self.header = Gtk.HeaderBar(title="akdCRM", subtitle="Commercial relationship laboratory • akdLang beta")
        self.header.set_show_close_button(True)
        self.refresh_button=button("Refresh", lambda *_: self.refresh())
        self.header.pack_end(self.refresh_button)
        self.set_titlebar(self.header)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=15)
        outer.set_border_width(22); self.add(outer)
        outer.pack_start(label("Commercial workspace", "page-title"), False, False, 0)
        outer.pack_start(label("FICTITIOUS DEMO DATA • separate local database" if os.environ.get("AKDCRM_DEMO")=="1" else "Local database • simulated academic workflow • no external data written automatically", "muted"), False, False, 0)
        cards = Gtk.Box(spacing=12)
        self.metrics=[]
        for title in ("CUSTOMERS","OPEN DEALS","WEIGHTED FORECAST","CONVERSION","OVERDUE"):
            card=Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
            card.get_style_context().add_class("card")
            card.pack_start(label(title,"muted"),False,False,0)
            v=label("—","metric"); self.metrics.append(v)
            card.pack_start(v,False,False,0);cards.pack_start(card,True,True,0)
        outer.pack_start(cards,False,False,0)
        self.feedback=label("Ready. Select a record before using its actions.", "feedback")
        self.feedback.set_line_wrap(True)
        outer.pack_start(self.feedback,False,False,0)
        self.tabs=Gtk.Notebook();outer.pack_start(self.tabs,True,True,0)
        self.tables={}
        self.action_buttons={}
        self.busy=False
        self.customers=[]
        self.deals={}
        self.activity_states={}

        self.make_table("Customers", ["ID","Contact","Company","Email","CNPJ"],
                        [("New customer",self.new_customer),("Export CSV",self.export_customers)])
        self.make_table("Pipeline", ["ID","Customer","Opportunity","Value","Stage","Probability"],
                        [("New opportunity",self.new_deal),("Advance stage",self.advance),
                         ("Mark lost",self.lose)])
        self.make_table("Activities", ["ID","Customer","Activity","Due (local)","Status"],
                        [("Schedule activity",self.new_activity),("Complete",self.complete)])
        self.make_table("Stage analysis", ["Stage","Opportunity count","Mean probability"], [])
        self.make_table("Audit", ["ID","Entity","Entity ID","Action","UTC timestamp","SHA-256"],
                        [])
        self.status=label("Starting…","muted")
        outer.pack_start(self.status,False,False,0)
        self.tables["Pipeline"][1].get_selection().connect("changed",self.sync_actions)
        self.tables["Activities"][1].get_selection().connect("changed",self.sync_actions)
        self.sync_actions()
        self.refresh()

    def close(self,*_):
        self.executor.shutdown(wait=False, cancel_futures=True)
        Gtk.main_quit()

    def make_table(self,title,headers,actions):
        panel=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        panel.set_border_width(14)
        toolbar=Gtk.Box(spacing=8)
        for i,(text,cb) in enumerate(actions):
            btn=button(text,cb,i==0)
            self.action_buttons[text]=btn
            toolbar.pack_start(btn,False,False,0)
        panel.pack_start(toolbar,False,False,0)
        if title=="Pipeline":
            self.pipeline_hint=label("Select an opportunity from the list below.","muted")
            panel.pack_start(self.pipeline_hint,False,False,0)
        store=Gtk.ListStore(*([str]*len(headers)))
        search=Gtk.SearchEntry(); search.set_placeholder_text("Search this view")
        filtered=store.filter_new()
        filtered.set_visible_func(lambda m,it,d: not search.get_text() or search.get_text().casefold() in " ".join(str(m[it][j]) for j in range(len(headers))).casefold())
        search.connect("search-changed",lambda *_:filtered.refilter())
        panel.pack_start(search,False,False,0)
        sorted_model=Gtk.TreeModelSort(model=filtered)
        view=Gtk.TreeView(model=sorted_model)
        for i,h in enumerate(headers):
            cell=Gtk.CellRendererText()
            c=Gtk.TreeViewColumn(h,cell,text=i);c.set_resizable(True);c.set_sort_column_id(i)
            if i in (1,2): c.set_expand(True)
            view.append_column(c)
        scroll=Gtk.ScrolledWindow();scroll.set_policy(Gtk.PolicyType.AUTOMATIC,Gtk.PolicyType.AUTOMATIC)
        scroll.add(view);panel.pack_start(scroll,True,True,0)
        self.tables[title]=(store,view)
        self.tabs.append_page(panel,Gtk.Label(label=title))

    def show_feedback(self,message,kind="info"):
        self.feedback.set_text(message)
        ctx=self.feedback.get_style_context()
        for klass in ("success","error"):
            ctx.remove_class(klass)
        if kind in ("success","error"):
            ctx.add_class(kind)

    def selected_id(self,section):
        m,it=self.tables[section][1].get_selection().get_selected()
        return m[it][0] if it is not None else None

    def sync_actions(self,*_):
        deal_id=self.selected_id("Pipeline")
        stage=self.deals.get(deal_id,-1)
        enabled,next_stage=pipeline_actions(stage)
        advance=self.action_buttons["Advance stage"]
        advance.set_label("Advance to "+next_stage if next_stage else "Advance stage")
        advance.set_sensitive(enabled and not self.busy)
        self.action_buttons["Mark lost"].set_sensitive(enabled and not self.busy)
        explanation=("Select an open opportunity first." if deal_id is None else
                     "Closed opportunities cannot be changed." if not enabled else
                     "Advance the selected opportunity or close it as lost.")
        self.pipeline_hint.set_text(explanation)
        advance.set_tooltip_text(explanation)
        self.action_buttons["Mark lost"].set_tooltip_text(explanation)
        activity_id=self.selected_id("Activities")
        self.action_buttons["Complete"].set_sensitive(
            not self.busy and self.activity_states.get(activity_id)== "0")
        for key in ("New customer","Export CSV","New opportunity","Schedule activity"):
            self.action_buttons[key].set_sensitive(not self.busy)

    def set_busy(self,value):
        self.busy=value
        self.sync_actions()
        self.refresh_button.set_sensitive(not value)

    def selected(self,section):
        m,it=self.tables[section][1].get_selection().get_selected()
        if it is None:
            self.show_feedback("Select a row first.","error");return None
        return m[it][0]

    def refresh(self,notice=None):
        self.set_busy(True)
        self.status.set_text("Refreshing…")
        def read():
            run_worker("init")
            return [run_worker(x) for x in ("dashboard","customers","deals","activities","audit","stage-metrics")]
        self.async_do(read,lambda output:self.update_views(output,notice),self.failed)

    def async_do(self,fn,done,on_error=None):
        fut=self.executor.submit(fn)
        def end(f):
            try: value=f.result()
            except Exception as e:
                GLib.idle_add(lambda err=str(e): (on_error or self.status.set_text)(err));return
            GLib.idle_add(done,value)
        fut.add_done_callback(end)

    def update_views(self,output,notice=None):
        dashboard,customers,deals,activities,audit,metrics=output
        for w,v in zip(self.metrics,dashboard.split("\t")):w.set_text(v)
        self.customers=rows(customers);self.deals={}
        self.fill("Customers",[row[:4] + [format_cnpj(row[4]) or "—"] for row in self.customers])
        items=[]
        for a in rows(deals):
            self.deals[a[0]]=int(a[4])
            items.append(a[:3]+[show_money(a[3]),STAGES[int(a[4])],a[5]+"%"])
        self.fill("Pipeline",items)
        activity_rows=rows(activities)
        self.activity_states={a[0]:a[4] for a in activity_rows}
        self.fill("Activities",[a[:3]+[datetime.fromtimestamp(int(a[3])).strftime("%d %b %Y %H:%M"),"Done" if a[4]=="1" else "Open"] for a in activity_rows])
        self.fill("Stage analysis",[[STAGES[int(a[0])],a[1],a[2]] for a in rows(metrics)])
        self.fill("Audit",[a[:4]+[datetime.fromtimestamp(int(a[4]),timezone.utc).isoformat(),a[5]] for a in rows(audit)])
        self.status.set_text("Updated from the local SQLite database. All business rules: akdLang.")
        self.set_busy(False)
        if notice:self.show_feedback(notice,"success")

    def fill(self,title,items):
        s,view=self.tables[title]
        selected=self.selected_id(title)
        s.clear()
        for a in items:s.append(a)
        if selected is not None:
            model=view.get_model()
            for row in model:
                if row[0]==selected:
                    view.get_selection().select_path(row.path)
                    break

    def failed(self,error):
        self.set_busy(False)
        self.status.set_text("Operation rejected.")
        self.show_feedback(str(error),"error")

    def submit(self,*args):
        if self.busy:return
        self.set_busy(True)
        self.show_feedback("Processing…")
        self.status.set_text("Processing…")
        self.async_do(lambda:run_worker(*args),lambda result:self.refresh(result),self.failed)

    def confirm(self,title,message):
        d=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.QUESTION,
                            buttons=Gtk.ButtonsType.OK_CANCEL,text=title)
        d.format_secondary_text(message)
        result=d.run()
        d.destroy()
        return result==Gtk.ResponseType.OK

    def dialog(self,title,fields,command):
        lookup = command == "add-customer"
        d=Gtk.Dialog(title=title,transient_for=self,modal=True)
        d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Save",Gtk.ResponseType.OK)
        d.set_default_size(450,-1)
        box=d.get_content_area();box.set_border_width(18);box.set_spacing(8)
        widgets=[]
        errors={}
        for name,choices in fields:
            box.pack_start(label(name + " *"),False,False,0)
            if choices is None:
                w=Gtk.Entry()
            else:
                w=Gtk.ComboBoxText()
                for key,value in choices:w.append(str(key),value)
                if choices:w.set_active(0)
            widgets.append(w);box.pack_start(w,False,False,0)
            key = name.split(" (")[0].replace("Value in cents","Value").replace("Due date and time","Due date")
            errors[key] = (w, label("", "error"))
            box.pack_start(errors[key][1],False,False,0)
        if lookup:
            box.pack_start(label("CNPJ *","muted"),False,False,0)
            cnpj = Gtk.Entry()
            cnpj.set_placeholder_text("00.000.000/0000-00")
            cnpj.set_input_purpose(Gtk.InputPurpose.DIGITS)
            cnpj.connect("notify::text", mask_cnpj)
            box.pack_start(cnpj,False,False,0)
            widgets.append(cnpj)
            errors["CNPJ"] = (cnpj, label("", "error"))
            box.pack_start(errors["CNPJ"][1],False,False,0)
            lookup_status=label("Optional company lookup via BrasilAPI.","muted")
            box.pack_start(lookup_status,False,False,0)
            def reset_lookup(*_):
                lookup_status.set_text("Optional company lookup via BrasilAPI.")
                errors["CNPJ"][1].set_text("")
            cnpj.connect("changed", reset_lookup)
            def search(*_):
                errors["CNPJ"][1].set_text("")
                lookup_status.set_text("Consulting public registry…")
                def complete(name):
                    if d.get_visible() and cnpj_digits(cnpj.get_text()) == value:
                        widgets[1].set_text(name)
                        lookup_status.set_text("Review the returned company name.")
                value=cnpj_digits(cnpj.get_text())
                def lookup_failed(message):
                    if d.get_visible() and cnpj_digits(cnpj.get_text()) == value:
                        lookup_status.set_text(message.removeprefix("ERROR: CNPJ: "))
                        cnpj.grab_focus()
                self.async_do(lambda:run_worker("lookup",value),complete,lookup_failed)
            box.pack_start(button("Lookup company",search),False,False,0)
        status = label("")
        status.set_line_wrap(True)
        box.pack_start(status,False,False,0)

        def ready():
            d.set_sensitive(True)
            d.set_deletable(True)

        def failed(message):
            ready()
            status.set_text("")
            key, _, detail = message.removeprefix("ERROR: ").partition(": ")
            if key in errors:
                widget, output = errors[key]
                output.set_text(detail)
                widget.grab_focus()
            else:
                status.set_text(message)

        def process():
            for _, output in errors.values():
                output.set_text("")
            values = [w.get_text() if isinstance(w,Gtk.Entry) else w.get_active_id() or "" for w in widgets]
            if lookup:
                values[3] = cnpj_digits(values[3])
            d.set_sensitive(False)
            d.set_deletable(False)
            status.set_text("Processing…")

            def work():
                if command == "add-activity":
                    values[2] = local_timestamp(values[2])
                return run_worker(command, *values)

            def done(message):
                ready()
                d.destroy()
                self.refresh(message)

            self.async_do(work, done, failed)

        def response(dialog, result):
            if not dialog.get_sensitive():
                return
            if result == Gtk.ResponseType.OK:
                process()
            else:
                dialog.destroy()

        d.connect("response", response)
        d.show_all()

    def customer_choices(self):
        return [(c[0],c[1]+" • "+c[2]) for c in self.customers]

    def new_customer(self,*_):
        self.dialog("New customer",[("Contact name",None),("Company",None),("Email",None)],"add-customer")

    def export_customers(self,*_):
        d=Gtk.FileChooserDialog(title="Export customer CSV",parent=self,action=Gtk.FileChooserAction.SAVE)
        d.add_buttons("Cancel",Gtk.ResponseType.CANCEL,"Export",Gtk.ResponseType.OK)
        d.set_current_name("customers.csv")
        d.set_do_overwrite_confirmation(True)
        rc=d.run(); path=d.get_filename(); d.destroy()
        if rc==Gtk.ResponseType.OK and path:self.submit("export",path)

    def new_deal(self,*_):
        if not self.customers:self.status.set_text("Register a customer first.");return
        self.dialog("New opportunity",[("Customer",self.customer_choices()),("Opportunity title",None),("Value in cents (e.g. 129900 = R$ 1,299.00)",None)],"add-deal")

    def advance(self,*_):
        v=self.selected("Pipeline")
        if not v:return
        stage=self.deals.get(v,-1)
        enabled,target=pipeline_actions(stage)
        if not enabled:self.show_feedback("This opportunity is already closed.","error");return
        if stage==2 and not self.confirm("Close as won?", "This moves the opportunity to Won and closes it."):return
        self.submit("move",v,stage+1)

    def lose(self,*_):
        v=self.selected("Pipeline")
        if not v:return
        if not pipeline_actions(self.deals.get(v,-1))[0]:self.show_feedback("This opportunity is already closed.","error");return
        if self.confirm("Mark opportunity as lost?", "The opportunity will be closed and removed from the open forecast."):
            self.submit("move",v,4)

    def new_activity(self,*_):
        if not self.customers:self.status.set_text("Register a customer first.");return
        self.dialog("Schedule activity",[("Customer",self.customer_choices()),("Activity",None),("Due date and time (YYYY-MM-DD HH:MM, local time)",None)],"add-activity")

    def complete(self,*_):
        v=self.selected("Activities")
        if v:self.submit("finish",v)

def main():
    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme",False)
    provider=Gtk.CssProvider();provider.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    window=CRM();window.show_all();Gtk.main()

if __name__=="__main__":
    main()
