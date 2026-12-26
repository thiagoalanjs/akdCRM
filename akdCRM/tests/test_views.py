"""Exercise the real GTK models and worker with a disposable database."""
import os
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "native"))
import ui

if not ui.Gtk.init_check()[0]:
    print("SKIP | GTK3 views require a display")
    sys.exit(0)


def wait_for_refresh(window):
    deadline = time.monotonic() + 10
    while not window.status.get_text().startswith("Updated"):
        if time.monotonic() > deadline:
            raise AssertionError(window.status.get_text())
        ui.Gtk.main_iteration_do(False)
        time.sleep(0.01)


with tempfile.TemporaryDirectory() as tmp:
    os.environ["AKDCRM_DB"] = str(pathlib.Path(tmp) / "test.sqlite")
    ui.run_worker("init")
    ui.run_worker("add-customer", "Ana", "Co", "ana@example.org")
    ui.run_worker("add-deal", 1, "Website", 10000)
    ui.run_worker("add-activity", 1, "Call", 1)
    window = ui.CRM()
    try:
        wait_for_refresh(window)
        assert [m.get_text() for m in window.metrics][:3] == ["1", "1", "R$ 10,00"]
        for name, (store, view) in window.tables.items():
            search = next(w for w in view.get_parent().get_parent().get_children()
                          if isinstance(w, ui.Gtk.SearchEntry))
            model = view.get_model()
            assert len(model) == len(store) > 0, name
            for query, expected in [("no-such-record", 0), ("", len(store))]:
                search.set_text(query)
                search.emit("search-changed")
                assert len(model) == expected, name
            print("PASS | filter and restore", name)
        ui.run_worker("move", 1, 1)
        ui.run_worker("finish", 1)
        window.refresh()
        wait_for_refresh(window)
        assert window.deals == {"1": 1} and window.activity_states == {"1": "1"}
        assert [m.get_text() for m in window.metrics][2::2] == ["R$ 35,00", "0"]
        print("PASS | refresh pipeline, forecast and completed activity")
        def wait_until(predicate):
            deadline = time.monotonic() + 6
            while not predicate():
                assert time.monotonic() < deadline, "GTK response timeout"
                ui.Gtk.main_iteration_do(False)
                time.sleep(0.005)

        def form(open_dialog, values, cases):
            open_dialog()
            dialog = next(w for w in ui.Gtk.Window.list_toplevels()
                          if isinstance(w, ui.Gtk.Dialog) and w.get_visible())
            children = dialog.get_content_area().get_children()
            fields = [w for w in children if isinstance(w, (ui.Gtk.Entry, ui.Gtk.ComboBoxText))]
            save = dialog.get_widget_for_response(ui.Gtk.ResponseType.OK)

            def fill(data):
                for widget, value in zip(fields, data):
                    if isinstance(widget, ui.Gtk.Entry):
                        widget.set_text(value)
                    else:
                        widget.set_active(0 if value else -1)

            if len(fields) == 4:
                fields[3].set_text("123")
                lookup = next(w for w in children if isinstance(w, ui.Gtk.Button)
                              and w.get_label() == "Lookup company")
                lookup.clicked()
                output = children[children.index(fields[3])+1]
                wait_until(lambda: output.get_text() != "Consulting public registry…")
                assert output.get_text() == "Enter 12 letters or digits and 2 final digits."
                assert dialog.get_focus() == fields[3]
                fields[3].set_text("")
                print("PASS | optional CNPJ feedback")
            for index, value, message in cases:
                data = list(values)
                data[index] = value
                fill(data)
                save.clicked()
                wait_until(dialog.get_sensitive)
                assert dialog.get_visible()
                target = fields[index]
                assert children[children.index(target)+1].get_text() == message, message
                assert dialog.get_focus() == target or dialog.get_focus().is_ancestor(target)
                assert [w.get_text() if isinstance(w, ui.Gtk.Entry) else w.get_active_id() or ""
                        for w in fields[:3]] == data
                print("PASS |", dialog.get_title(), index, message)
            fill(values)
            save.clicked()
            wait_until(lambda: not dialog.get_visible())
            wait_for_refresh(window)
            print("PASS | corrected form saved")

        form(window.new_customer, ["Bea", "ACME", "bea+crm@example.org"], [
            (0, " ", "Required."), (1, "", "Required."),
            (2, "ana", "Enter one @ with text on both sides."),
            (2, "ana@local", "Enter a valid address such as name@example.org."),
            (2, "ANA@example.org", "Already registered.")])
        form(window.new_deal, ["1", "Support", "1200"], [
            (0, "", "Select a customer."), (1, "", "Required."),
            (2, "1.25", "Enter whole cents using digits only.")])
        form(window.new_activity, ["1", "Meeting", "2030-01-01 12:00"], [
            (0, "", "Select a customer."), (1, "", "Required."),
            (2, "2030-02-29 12:00", "Enter a valid local date and time (YYYY-MM-DD HH:MM).")])
        assert len(window.customers) == len(window.deals) == len(window.activity_states) == 2
    finally:
        window.executor.shutdown(wait=True)
