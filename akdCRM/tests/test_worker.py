"""End-to-end worker integration checks, complementary to native AKQUALY."""
import csv
import sqlite3

checks = []
import os, pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix="akdcrm-test-") as directory:
    db=pathlib.Path(directory)/"test.sqlite"
    env=dict(os.environ,AKDCRM_DB=str(db))
    def call(*args, fail=False):
        r=subprocess.run([str(root/"akdcrm-worker"),*map(str,args)],cwd=root,env=env,capture_output=True,text=True,timeout=15)
        assert r.returncode == int(fail), (args,r.returncode,r.stdout,r.stderr)
        return r.stdout.strip()
    def check(case,condition):
        assert condition,case
        checks.append(case)
        print("PASS | "+case)
    call("init");check("fresh dashboard",call("dashboard").split("\t")[:2]==["0","0"])
    call("add-customer","O'Connor","Northwind","alice@example.org", "00123456000190")
    check("customer persisted across worker invocations","O'Connor" in call("customers"))
    call("add-customer","Duplicate","Northwind","ALICE@example.org", "00123456000190",fail=True)
    check("duplicate rejection preserved one row",len(call("customers").splitlines())==1)
    call("add-deal",1,"Website",250000)
    call("move",1,3,fail=True);check("invalid transition rejected",call("deals").split("\t")[4]=="0")
    call("move",1,1);check("valid transition",call("deals").split("\t")[4:]==["1","35"])
    check("forecast calculation",call("dashboard").split("\t")[2]=="R$ 875,00")
    check("matrix projection",call("stage-metrics").splitlines()[1]=="1\t1\t35.0%")
    call("add-activity",1,"Follow up",1000)
    check("overdue activity computed",call("dashboard").split("\t")[4]=="1")
    call("finish",1);check("activity done",call("activities").endswith("\t1"))
    call("finish",1,fail=True);check("duplicate completion blocked",len(call("audit").splitlines())==5)
    dest=pathlib.Path(directory)/"customers.csv"
    call("export",dest);check("CSV exported",dest.exists() and "O'Connor" in dest.read_text())
    call("lookup","../../",fail=True);check("invalid external lookup refused",len(call("customers").splitlines())==1)
    call("move",1,2)
    check("Qualified to Proposal",call("deals").split("\t")[4:]==["2","70"])
    call("move",1,3)
    check("Proposal to Won",call("deals").split("\t")[4:]==["3","100"])
    call("move",1,4,fail=True)
    check("Won cannot become Lost",call("deals").split("\t")[4:]==["3","100"])
    call("add-deal",1,"Another opportunity",400000)
    call("move",2,4)
    check("Open opportunity becomes Lost",any(r.split("\t")[0]=="2" and r.split("\t")[4:]==["4","0"] for r in call("deals").splitlines()))
    call("move",2,1,fail=True)
    check("Lost cannot be reopened",any(r.split("\t")[0]=="2" and r.split("\t")[4:]==["4","0"] for r in call("deals").splitlines()))
    check("Won and Lost excluded from open forecast",call("dashboard").split("\t")[1:4]==["0","R$ 0,00","50.0%"])

    def snapshot():
        with sqlite3.connect(db) as conn:
            return list(conn.iterdump())

    before = snapshot()
    for label, args in [
        ("blank name", ("add-customer", " ", "Co", "a@example.org", "00123456000190")),
        ("oversized company", ("add-customer", "Ana", "x"*101, "a@example.org", "00123456000190")),
        ("invalid email", ("add-customer", "Ana", "Co", "a@local", "00123456000190")),
        ("unknown deal customer", ("add-deal", 999, "Quote", 1)),
        ("zero amount", ("add-deal", 1, "Quote", 0)),
        ("amount above limit", ("add-deal", 1, "Quote", 1000000001)),
        ("decimal cents", ("add-deal", 1, "Quote", "1.5")),
        ("oversized title", ("add-deal", 1, "x"*121, 1)),
        ("unknown deal", ("move", 999, 1)),
        ("missing activity", ("finish", 999)),
        ("unknown activity customer", ("add-activity", 999, "Call", 1)),
        ("zero due date", ("add-activity", 1, "Call", 0)),
        ("blank activity", ("add-activity", 1, " ", 1)),
    ]:
        call(*args, fail=True)
        check(label + " rejected without writes", snapshot() == before)

    call("add-deal", 1, "x"*120, 1000000000)
    call("move", 3, 1)
    before = snapshot()
    for stage in (0, 1, 3, 5):
        call("move", 3, stage, fail=True)
        check(f"stage 1 to {stage} rejected without writes", snapshot() == before)
    call("move", 3, 4)
    check("loss from qualified", call("dashboard").split("\t")[1:4] == ["0", "R$ 0,00", "33.3%"])
    call("add-deal", 1, "Small", 1)
    call("move", 4, 1)
    call("move", 4, 2)
    call("move", 4, 4)
    check("loss from proposal", call("dashboard").split("\t")[3] == "25.0%")
    call("add-activity", 1, "Future", 4102444800)
    check("future and completed activities excluded", call("dashboard").split("\t")[4] == "0")
    call("add-customer", 'João, "J"', "+Empresa", "joao@example.org", "00123456000190")
    call("export", dest)
    with dest.open(encoding="utf-8", newline="") as stream:
        records = list(csv.reader(stream))
    check("CSV quoting and formula protection", len(records) == 3 and
          records[-1][1:] == ['João, "J"', "'+Empresa", "joao@example.org", "00123456000190"])

    # Force the second write of a transaction to fail after updating the deal.
    call("add-deal", 1, "Atomic", 500)
    with sqlite3.connect(db) as conn:
        conn.execute("""CREATE TRIGGER reject_audit BEFORE INSERT ON audit
                        BEGIN SELECT RAISE(ABORT, 'audit unavailable'); END""")
    before = snapshot()
    call("move", 5, 1, fail=True)
    check("audit failure rolls back stage change", snapshot() == before)
print(f"{len(checks)}/{len(checks)} worker checks passed")
