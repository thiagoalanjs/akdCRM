"""End-to-end worker integration checks, complementary to native AKQUALY."""
import os, pathlib, subprocess, tempfile
root=pathlib.Path(__file__).resolve().parent.parent
with tempfile.TemporaryDirectory(prefix="akdcrm-test-") as directory:
    db=pathlib.Path(directory)/"test.sqlite"
    env=dict(os.environ,AKDCRM_DB=str(db))
    def call(*args, fail=False):
        r=subprocess.run([str(root/"akdcrm-worker"),*map(str,args)],cwd=root,env=env,capture_output=True,text=True,timeout=15)
        assert (r.returncode!=0)==fail, (args,r.returncode,r.stdout,r.stderr)
        return r.stdout.strip()
    def check(case,condition):
        assert condition,case
        print("PASS | "+case)
    call("init");check("fresh dashboard",call("dashboard").split("\t")[:2]==["0","0"])
    call("add-customer","O'Connor","Northwind","alice@example.org")
    check("customer persisted across worker invocations","O'Connor" in call("customers"))
    call("add-customer","Duplicate","Northwind","ALICE@example.org",fail=True)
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
print("18/18 worker checks passed")
