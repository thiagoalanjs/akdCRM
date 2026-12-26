# akdCRM | Academic beta

**An applied demonstration of [akdLang](https://github.com/thiagoalanjs/akdlang)** — Academic Knowledge Development Language.

A desktop customer relationship and sales-pipeline laboratory for Ubuntu/Linux. The business layer, persistence, validation, forecasting, audit events, external lookup and CSV export are written in akdLang. GTK3 is accessed through a thin PyGObject presentation bridge; Python does not implement the CRM rules. The project is educational and experimental, not a commercial or production-ready CRM.

## Quick start (Ubuntu)

Install akdLang SE 1.0.0-alpha.2 first, including the compiler on PATH. Then:

```bash
sudo apt install python3 python3-gi gir1.2-gtk-3.0 libsqlite3-0 libcurl4t64
./build.sh
./test.sh
./run.sh
```

For a populated **fictitious**, isolated demo:

```bash
./demo.sh
```

The default database is created at `data/crm.sqlite`; the demo creates a fresh database under `data/demo.*` and does not modify the default database. No real customer data should be committed or shipped. Set `AKDLANGC=/absolute/path/akdlangc` to select an alternate compiler.

## Features

- Contact and company registration with unique email validation.
- Sales opportunities: lead → qualified → proposal → won, or lost.
- Pipeline counts, weighted revenue forecasting in integer cents, conversion rate and stage statistics; an activity queue and overdue count.
- Activity creation and completion; recent audit events with SHA-256 content fingerprints.
- New customers require a numeric CNPJ. The worker accepts `add-customer NAME COMPANY EMAIL CNPJ` with 14 unformatted digits. GTK applies the mask automatically.
- Optional on-demand public company name lookup using [BrasilAPI](https://brasilapi.com.br/docs). A lookup does not save or overwrite local records. TLS verification remains enabled; responses must match the requested identifier.
- Customer CSV export with basic spreadsheet-formula neutralization.
- Native desktop dashboard, search, tables, forms and selection controls.

## Language capabilities

| Feature | Purpose |
|---|---|
| DEFINITION | Meaningful aliases for customer and opportunity identifiers, cents and probability. Aliases are not distinct types. |
| STRUCT | Customer and opportunity snapshots with value semantics. |
| LIVE STRUCT, NULL | Linked pipeline and activity lists, shared identity and safe termination. |
| REF | Mutate a deal through a validated stage transition. |
| FBACK | Filter open and won deals; native test callbacks. |
| CONST, SWITCH, FOR, WHILE | Domain constraints, stage rules, aggregation. |
| Vector, Matrix, AKSTAT | Counts, stage probabilities, statistical tests. |
| AKDB, AKJSON | SQLite storage, bound parameters, transactions, API payload validation. |
| AKSTR, AKREGEX, AKCONVERT | Input validation, parsing, normalization. |
| AKNET | Public HTTPS company lookup. |
| AKTIME, AKFORMAT | UTC audit time and monetary/percentage formatting. |
| AKCRYPTO | SHA-256 event fingerprints (not a tamper-proof audit trail). |
| AKCSV | Customer export. |
| AKQUALY | Functional and security checks, callback timing, JSON and JUnit evidence, GC stress. |

STRONG DEFINITION is not used because it is not implemented in the tested version.

## Source layout

```text
worker.akdl             CLI application service and presentation protocol
src/domain.akdl         types, rules, statistics and linked structures
src/storage.akdl        schema, transactions, audit and CSV
src/integrations.akdl   external company lookup and response validation
native/ui.py            GTK3 presentation bridge only
tests/test_crm.akdl     AKQUALY native suite
tests/test_worker.py    process-level integration checks
tests/test_ui_policy.py headless presentation regression checks
build.sh / run.sh       build and launch
test.sh / demo.sh       validation and isolated demonstration
docs/                   architecture, limitations and verification
evidence/               actual test output (normal, GC stress and negative control)
```

## Verification

- Rebuilt the akdLang compiler from official main commit `66c0cb3b86509ee7e8ad88dd6bad40f380e347aa` (39 required source files matched the Git blob hashes). It reports SE 1.0.0-alpha.2, x86_64 Linux.
- AKQUALY: 103/103 passed in normal and GC-stress execution; a deliberate failing test produces 103/104 and exit code 1.
- Process-level functional tests: 40/40 passed, including the complete pipeline lifecycle and closed-stage rejection.
- Registration fields: 80/80 checks passed, including exact validation feedback. Email checks cover syntax and duplicates only. No SMTP configuration is needed.
- Live BrasilAPI HTTPS lookup of the documented public example CNPJ returned OPEN KNOWLEDGE BRASIL, exit 0.
- GTK bridge syntax, installed PyGObject/GTK3 import, CSS parsing and six headless presentation regression groups checked. GTK3 registration dialogs, model filters and refresh passed with a local display. The GUI has **not** undergone visual or end-to-end click validation. No screenshot is fabricated.

The full `./test.sh` also runs process-level tests and headless presentation checks. See [quality evidence](docs/QA.md) and [interface correction](docs/UI-PATCH.md).

## Limitations

First experimental slice: no authentication, roles, multi-user access control, client editing/deletion, emailing, calendar sync, full CRM permissions, or production deployment. Do not use real personal or sensitive customer data in the demonstration. Weighted probabilities are fixed, illustrative business assumptions, not calibrated predictions. The audit fingerprint is an integrity hint, not a signed or immutable audit log.
