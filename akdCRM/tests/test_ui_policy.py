"""Headless presentation-policy regression: no real widgets/clicks."""
import sys, pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/"native"))
import ui
provider=ui.Gtk.CssProvider()
errors=[]
provider.connect("parsing-error",lambda _,section,error: errors.append(str(error)))
provider.load_from_data(ui.CSS)
assert not errors,errors
print("PASS | GTK CSS parses")
assert ui.pipeline_actions(-1)==(False,None)
assert ui.pipeline_actions(0)==(True,"Qualified")
assert ui.pipeline_actions(1)==(True,"Proposal")
assert ui.pipeline_actions(2)==(True,"Won")
assert ui.pipeline_actions(3)==(False,None)
assert ui.pipeline_actions(4)==(False,None)
print("PASS | enabled states and next-stage labels")
class Bridge:
    def __init__(self,stage,selected="42",confirmed=True):
        self.stage,self.deals,self.selected_value,self.confirmed=stage,{"42":stage},selected,confirmed
        self.calls=[]
    def selected(self,section):return self.selected_value
    def show_feedback(self,*args):self.calls.append(("feedback",*args))
    def confirm(self,*args):return self.confirmed
    def submit(self,*args):self.calls.append(args)

for stage in range(3):
    b=Bridge(stage)
    ui.CRM.advance(b)
    assert b.calls==[("move","42",stage+1)]
for stage in (3,4):
    b=Bridge(stage)
    ui.CRM.advance(b)
    assert b.calls[0][0]=="feedback"
b=Bridge(2,confirmed=False);ui.CRM.advance(b);assert not b.calls
b=Bridge(0,selected=None);ui.CRM.advance(b);assert not b.calls
print("PASS | advance callback routes the right command and blocks invalid transitions")
for stage in range(3):
    b=Bridge(stage);ui.CRM.lose(b);assert b.calls==[("move","42",4)]
b=Bridge(0,confirmed=False);ui.CRM.lose(b);assert not b.calls
b=Bridge(3);ui.CRM.lose(b);assert b.calls[0][0]=="feedback"
print("PASS | lost callback requires confirmation and blocks closed stage")
assert ui.show_money(1722000)=="R$ 17.220,00"
print("PASS | currency display")

for value in ("", "  ", "2025-02-29 12:00", "2024-04-31 12:00", "2024-01-01 24:00",
              "2024-01-01 12:60", "2024-1-1 1:1", "31/12/2026", "1960-01-01 01:01"):
    try:
        ui.local_timestamp(value)
    except ValueError as exc:
        assert str(exc) == ("Due date: Enter a valid local date and time (YYYY-MM-DD HH:MM)."
                            if value.strip() else "Due date: Required.")
    else:
        raise AssertionError(value)
assert ui.local_timestamp("2024-02-29 12:00") > 0
print("PASS | local dates, leap years and exact error messages")
