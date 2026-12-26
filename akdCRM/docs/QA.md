# Verification and risk notes

Date: 2026-12-26. Compiler: akdLang SE 1.0.0-alpha.2 (Linux x86_64).
Compiler source commit: 66c0cb3b86509ee7e8ad88dd6bad40f380e347aa.
All 39 compiler source blobs used in the rebuild matched Git hashes.

| Campaign | Result | Evidence |
|---|---|---|
| Native AKQUALY | 103/103 | [JSON](../evidence/normal/results.json), [JUnit](../evidence/normal/junit.xml), [log](../evidence/normal/test.log) |
| Native AKQUALY with GC stress | 103/103 | [JSON](../evidence/stress/results.json), [JUnit](../evidence/stress/junit.xml), [log](../evidence/stress/test.log) |
| Negative control | 103/104, exit 1 expected | [JSON](../evidence/negative/results.json), [JUnit](../evidence/negative/junit.xml), [log](../evidence/negative/test.log) |
| Worker-level functional suite | 40/40 | [log](../evidence/worker.log) |
| Registration fields and exact messages | 80/80 | [log](../evidence/fields.log) |
| Live company lookup | HTTP success, public documented CNPJ | [log](../evidence/api-live.log) |
| Headless presentation regression | 6 groups passed | [log](../evidence/ui-policy.log) |
| Graphical environment | 39 checks passed including dialogs, filters and refresh | [test](../tests/test_views.py) |

## Visual acceptance checklist (pending)

1. Launch application; verify layout, contrast and responsive sizing.
2. Add valid and invalid contact, observe immediate feedback.
3. Duplicate email is rejected by the worker; source record remains unchanged.
4. Create opportunity, advance through stages, mark lost, reject invalid transitions.
5. Inspect exact amount, weighted forecast, conversion and stage analysis.
6. Add activity with date/time; mark complete; check overdue count and audit history.
7. Search each table and check selections after refresh.
8. Perform a public CNPJ lookup; close dialog during pending request; verify UI remains responsive.
9. Export CSV and inspect escaping; confirm overwrite interaction.
10. Open separate demo; verify default database not modified.

Do not treat unexecuted visual scenarios as passed. This is not a full security assessment.

## Business rule review

- Of 25 stage pairs, six are legal. Lead, Qualified and Proposal each permit the next stage or Lost. Won and Lost are terminal.
- Amounts range from 1 to 1,000,000,000 cents. Forecast truncates fractional cents per open deal before summing. Two one-cent proposals therefore contribute zero. Confirm this rounding convention with the business owner.
- Conversion uses only closed deals. A task is overdue strictly after its deadline while unfinished.
- Rejected commands preserve the entire SQLite dump. A forced audit insert failure also rolls back the stage change.
- Email validation checks local syntax and uniqueness only. The CNPJ format check alone does not establish registration validity.

Run `sh build.sh && sh test.sh` from the application directory. The GTK3 model checks explicitly skip without a display. The live API call is separate from the offline suite.

## Registration field coverage

The dialog keeps entered values and focuses the first reported error. Correct it and save again. Messages follow the application's English interface.

| Field | Accepted | Rejected |
|---|---|---|
| Contact name, company | 1–100 characters, including accents | Missing, whitespace only, control characters, too long |
| Email | ASCII dot-atom, tags, subdomains, up to 64 characters before @ and 254 total | Missing, spaces, repeated dots, malformed labels, invalid @ count, duplicate ignoring case |
| Required CNPJ | 14 digits with automatic GTK formatting | Empty, incomplete or nonnumeric worker input |
| Customer selection | Existing ID | Empty, malformed or missing record |
| Opportunity title, activity | 1–120 characters | Missing, whitespace only, controls, too long |
| Value | 1–1000000000 whole cents | Missing, fractions, signs, non-digits, out of range |
| Local deadline | YYYY-MM-DD HH:MM after Unix epoch, including leap dates | Missing, nonexistent dates, malformed times, out of range |

Email uses a practical ASCII subset with an alphabetic final domain label of 2–63 letters. Quoted addresses and internationalized mailboxes are unsupported. No DNS, SMTP, mailbox existence or ownership check is performed. Existing records remain unchanged. New customers require a 14-digit CNPJ. GTK displays 00.000.000/0000-00. Storage and CSV use plain digits. Older records remain without a CNPJ. BrasilAPI lookup is optional. No check-digit validation is performed.

Run tests/test_fields.py for exact messages and database invariants. Run tests/test_views.py with GTK3 and a display for focus, correction, resubmission and refresh.
