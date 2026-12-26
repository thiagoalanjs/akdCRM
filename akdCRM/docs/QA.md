# Verification and risk notes

Date: 2026-12-26. Compiler: akdLang SE 1.0.0-alpha.2 (Linux x86_64; graphical Ubuntu run not yet tested).
Compiler source commit: 66c0cb3b86509ee7e8ad88dd6bad40f380e347aa.
All 39 compiler source blobs used in the rebuild matched Git hashes.

| Campaign | Result | Evidence |
|---|---|---|
| Native AKQUALY | 47/47 | [JSON](../evidence/normal/results.json), [JUnit](../evidence/normal/junit.xml), [log](../evidence/normal/test.log) |
| Native AKQUALY with GC stress | 47/47 | [JSON](../evidence/stress/results.json), [JUnit](../evidence/stress/junit.xml), [log](../evidence/stress/test.log) |
| Negative control | 47/48, exit 1 expected | [JSON](../evidence/negative/results.json), [JUnit](../evidence/negative/junit.xml), [log](../evidence/negative/test.log) |
| Worker-level functional suite | 18/18 | [log](../evidence/worker.log) |
| Live company lookup | HTTP success, public documented CNPJ | [log](../evidence/api-live.log) |
| Headless presentation regression | 5 groups passed | [log](../evidence/ui-policy.log) |
| Graphical environment | GTK3 imported; no display available | [log](../evidence/gtk.log) |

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
