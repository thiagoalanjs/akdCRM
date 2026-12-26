# akdCRM

**Customer Relationship Management · An applied akdLang laboratory**

[akdLang](https://github.com/thiagoalanjs/akdlang) | [Application documentation](akdCRM/README.md) | [Architecture](akdCRM/docs/ARCHITECTURE.md) | [Quality evidence](akdCRM/docs/QA.md)

akdCRM is an experimental native desktop CRM that demonstrates how *Academic Knowledge Development Language* can support a real application architecture. The application is a learning and integration project, not a production-ready CRM.

## What it demonstrates

- Customer registration, search, sales opportunities and an activity queue.
- Validated sales stages, weighted revenue forecast, conversion metrics and overdue reminders.
- SQLite transactions and bound SQL parameters, audit fingerprints, CSV export, and optional HTTPS company lookup.
- GTK3 desktop presentation through PyGObject; business logic, persistence and integration are implemented in **akdLang**.

| Language capability | Example use |
| --- | --- |
| `STRUCT`, `LIVE STRUCT`, `DEFINITION`, `REF` | Domain records, linked lists, typed aliases and validated transitions |
| `FBACK`, `Vector`, `Matrix` | Filtering, pipeline analytics and native tests |
| AKDB, AKNET, AKJSON, AKCRYPTO, AKCSV | Database, HTTP, JSON, audit fingerprints and export |
| AKQUALY | Native assertions, callback-driven tests and JSON/JUnit reports |

## Run locally

Install **akdLang SE 1.0.0-alpha.2** and its compiler first. On Ubuntu 24.04:

```bash
git clone https://github.com/thiagoalanjs/akdCRM.git
cd akdCRM/akdCRM
sudo apt install python3 python3-gi gir1.2-gtk-3.0 libsqlite3-0 libcurl4t64
./build.sh
./test.sh
./demo.sh
```

The demo creates an isolated, fictitious database on each launch. Use `./run.sh` for the regular local database, or pass the original demo database path with `AKDCRM_DB` to resume it. Select an open opportunity in Pipeline to see its available actions.

## Quality evidence

| Verification | Result |
| --- | --- |
| AKQUALY native suite | 103/103 |
| Native suite with GC stress | 103/103 |
| Deliberately failing control | Rejected; expected exit 1 |
| Worker-level integration | 40/40 |
| Registration fields and exact messages | 80/80 |
| Headless GTK presentation regression | 6 groups passed |
| Live HTTPS company lookup | Passed with a public test identifier |
| Full graphical interaction tests | Pending |

See the [reproducible test results](akdCRM/evidence/) and [verification limitations](akdCRM/docs/QA.md). A working Ubuntu desktop is required to verify the GUI visually.

## Project structure

```text
akdCRM/
  worker.akdl           Application service
  src/                  Domain, storage and API integration in akdLang
  native/               GTK3 presentation bridge
  tests/                AKQUALY, worker and presentation checks
  docs/                 Architecture and QA
  evidence/             Reproducible test output
```

**Data and security:** use fictional records only. Do not commit local databases, customer exports, credentials or sensitive data. This prototype does not provide authentication, production-grade access control or a tamper-proof audit trail.
