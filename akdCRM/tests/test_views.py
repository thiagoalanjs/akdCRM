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
    ui.run_worker("add-customer", "Ana", "Co", "ana@example.org", "00123456000190")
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

            if open_dialog == window.new_customer:
                cnpj = fields[3]
                cnpj.set_text("abc!١")
                assert cnpj.get_text() == ""
                for char in "00123456000190":
                    cnpj.emit("insert-at-cursor", char)
                    wait_until(lambda: cnpj.get_position() == len(cnpj.get_text()))
                assert cnpj.get_text() == "00.123.456/0001-90", cnpj.get_text()
                cnpj.emit("insert-at-cursor", "9")
                assert cnpj.get_text() == "00.123.456/0001-90"
                wait_until(lambda: cnpj.get_position() == len(cnpj.get_text()))
                cnpj.emit("backspace")
                assert cnpj.get_text() == "00.123.456/0001-9", cnpj.get_text()
                cnpj.set_text("19.131.243/0001-97")
                assert cnpj.get_text() == "19.131.243/0001-97"
                cnpj.set_text("1a2b3")
                assert cnpj.get_text() == "12.3"
                print("PASS | numeric CNPJ mask, leading zeros, typing, overflow and deletion")
                lookup = next(w for w in children if isinstance(w, ui.Gtk.Button)
                              and w.get_label() == "Lookup company")
                lookup.clicked()
                output = children[children.index(fields[3])+2]
                wait_until(lambda: output.get_text() != "Consulting public registry…")
                assert output.get_text() == "Enter exactly 14 digits."
                assert dialog.get_focus() == fields[3]
                fields[3].set_text("")
                print("PASS | optional CNPJ feedback")


            assert len(fields) == len(values), f"Missing test data for {dialog.get_title()}"
            # Exercise every required widget independently with the other fields valid.
            empty_cases = [
                (i, "", "Select a customer." if isinstance(w, ui.Gtk.ComboBoxText) else "Required.")
                for i, w in enumerate(fields)
            ]
            errors = [children[children.index(w)+1] for w in fields]
            for index, value, message in empty_cases + cases:
                data = list(values)
                data[index] = value
                fill(data)
                save.clicked()
                wait_until(dialog.get_sensitive)
                assert dialog.get_visible()
                target = fields[index]
                actual = [output.get_text() for output in errors]
                expected = [message if i == index else "" for i in range(len(fields))]
                assert actual == expected, (dialog.get_title(), index, expected, actual)
                assert dialog.get_focus() == target or dialog.get_focus().is_ancestor(target)
                assert [w.get_text() if isinstance(w, ui.Gtk.Entry) else w.get_active_id() or ""
                        for w in fields] == data
                print("PASS |", dialog.get_title(), index, message)
            fill(values)
            save.clicked()
            wait_until(lambda: not dialog.get_visible())
            wait_for_refresh(window)
            print("PASS | corrected form saved")

        form(window.new_customer, ["Caio Gol", "dfgdg", "caio+crm@example.org", "19.131.243/0001-97"], [
            (3, "12.3", "Enter exactly 14 digits."),
            (0, " ", "Required."), (1, " ", "Required."),
            (0, "x"*101, "Maximum 100 characters."),
            (1, "x"*101, "Maximum 100 characters."),
            (2, " ", "Required."),
            (2, "a b@example.org", "Remove spaces."),
            (2, "x"*255, "Maximum 254 characters."),
            (2, "x"*65+"@example.org", "Maximum 64 characters before @."),
            (2, "ana", "Enter one @ with text on both sides."),
            (2, "ana@local", "Enter a valid address such as name@example.org."),
            (2, "ANA@example.org", "Already registered.")])
        assert any(row[4] == "19131243000197" for row in window.customers)
        form(window.new_deal, ["1", "Support", "1200"], [
            (1, "x"*121, "Maximum 120 characters."),
            (2, "0", "Enter 1 to 1000000000 cents."),
            (2, "1000000001", "Enter 1 to 1000000000 cents."),
            (2, "1.25", "Enter whole cents using digits only.")])
        form(window.new_activity, ["1", "Meeting", "2030-01-01 12:00"], [
            (1, "x"*121, "Maximum 120 characters."),
            (2, "2030-02-29 12:00", "Enter a valid local date and time (YYYY-MM-DD HH:MM).")])
        assert len(window.customers) == len(window.deals) == len(window.activity_states) == 2
    finally:
        window.executor.shutdown(wait=True)
