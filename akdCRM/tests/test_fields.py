"""Exact worker feedback and persistence contract for each registration field."""
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile

worker = Path(__file__).resolve().parents[1] / "akdcrm-worker"
checks = 0


def expect(args, message, rejected=False):
    global checks
    result = subprocess.run([worker, *args], env=dict(os.environ, AKDCRM_DB=str(db)),
                            text=True, capture_output=True, timeout=10)
    expected = ("ERROR: " if rejected else "OK: ") + message
    assert (result.returncode, result.stdout.strip()) == (int(rejected), expected), (args, result, expected)
    checks += 1


def invalid(base, index, value, message):
    args = list(base)
    args[index] = value
    expect(args, message, True)


with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "fields.sqlite"
    customer = ["add-customer", "Ana", "Co", "ana@example.org", "00123456000190"]
    deal = ["add-deal", "1", "Quote", "1"]
    task = ["add-activity", "1", "Call", "1"]
    expect(customer, "customer registered.")
    expect(deal, "opportunity created.")
    expect(task, "activity scheduled.")
    with sqlite3.connect(db) as conn:
        before = list(conn.iterdump())
        for args, index, field, limit in [
            (customer, 1, "Contact name", 100), (customer, 2, "Company", 100),
            (customer, 3, "Email", 254), (deal, 2, "Opportunity title", 120),
            (task, 2, "Activity", 120),
        ]:
            for value, reason in [("", "Required."), ("   ", "Required."),
                                  ("a\tb", "Remove control characters."),
                                  ("x"*(limit+1), f"Maximum {limit} characters.")]:
                invalid(args, index, value, f"{field}: {reason}")
        for value, reason in [
            ("ANA@example.org", "Already registered."),
            ("a b@example.org", "Remove spaces."),
            ("a"*65+"@example.org", "Maximum 64 characters before @."),
            *[(v, "Enter one @ with text on both sides.") for v in ("ana", "@domain.org", "ana@", "a@@b.org")],
            *[(v, "Enter a valid address such as name@example.org.") for v in
              ("a@local", "a@b..org", ".a@b.org", "a..b@c.org", "a@-b.org", "a@b-.org", "a@b.9")],
        ]:
            invalid(customer, 3, value, "Email: " + reason)
        for args in (deal, task):
            for value in ("", "abc", "-1"):
                invalid(args, 1, value, "Customer: Select a customer.")
            for value in ("0", "999"):
                invalid(args, 1, value, "Customer: Customer does not exist.")
        invalid(deal, 3, "", "Value: Required.")
        for value in ("-1", "1.25", "1,25", "1e2", " 1", "abc"):
            invalid(deal, 3, value, "Value: Enter whole cents using digits only.")
        for value in ("0", "1000000001"):
            invalid(deal, 3, value, "Value: Enter 1 to 1000000000 cents.")
        invalid(task, 3, "", "Due date: Required.")
        for value in ("0", "-1", "abc", "1.1", "253402214400"):
            invalid(task, 3, value, "Due date: Enter a valid date and time.")
        assert conn.execute("SELECT cnpj FROM customers").fetchone() == ("00123456000190",)
        expect(customer[:3]+["other@example.org"], "CNPJ: Required.", True)
        for value in ("", " ", "123", "A9131243000197", "191312430001970", "19.131.243/0001-97"):
            invalid(customer[:3]+["other@example.org", ""], 4, value,
                    "CNPJ: Enter exactly 14 digits." if value.strip() else "CNPJ: Required.")
        expect(["lookup", ""], "CNPJ: Required.", True)
        for value in ("123", "A9131243000197", "191312430001970", "1234567890123A", "12.345.678/0001-00"):
            expect(["lookup", value], "CNPJ: Enter exactly 14 digits.", True)
        assert list(conn.iterdump()) == before
        email = "a"*64 + "@" + "b"*63 + "." + "c"*63 + "." + "d"*57 + ".org"
        assert len(email) == 254
        expect(["add-customer", "Á"*100, "B"*100, email, "19131243000197"], "customer registered.")
        invalid(customer, 3, "x" + email, "Email: Maximum 254 characters.")
        expect(["add-deal", "2", "x"*120, "1000000000"], "opportunity created.")
        expect(["add-activity", "2", "y"*120, "4102444800"], "activity scheduled.")
        assert conn.execute("SELECT name,company,email FROM customers WHERE id=2").fetchone() == ("Á"*100,"B"*100,email)
        assert conn.execute("SELECT count(*) FROM audit").fetchone() == (6,)

# Upgrade a pre-CNPJ database without changing existing contacts.
with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp) / "legacy.sqlite"
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE customers(id INTEGER PRIMARY KEY,name TEXT,company TEXT,email TEXT UNIQUE COLLATE NOCASE,created INTEGER)")
        conn.execute("INSERT INTO customers VALUES(1,'Legacy','Co','legacy@example.org',1)")
    expect(customer, "customer registered.")
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT name,cnpj FROM customers ORDER BY id").fetchall() == [
            ("Legacy", None), ("Ana", "00123456000190")]
    print("PASS | legacy customers preserved without invented CNPJ")
print(f"{checks}/{checks} field and message checks passed")
