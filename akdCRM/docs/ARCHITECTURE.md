# Architecture

The GTK presentation process invokes the compiled `akdcrm-worker` with an argument vector, never a shell. It displays responses and formats presentation-only fields. The worker is the sole authority for application rules, SQLite transactions, external network requests, stage transitions, calculations and CSV.

The storage module creates three domain tables and an audit table. Every supported mutation and audit event run in one transaction. Queries with data use bound parameters. The stage update checks the earlier stage in the update predicate. The default database is private to the local user; the demo database is separate. No credentials are hardcoded.

The domain module uses value snapshots and linked LIVE STRUCTs to hydrate deal and activity lists from storage. Each query creates a fresh list. Returning/assigning a LIVE STRUCT shares identity, and NULL terminates the chain. The forecast sums cents weighted by fixed integer percentage probabilities; the individual weighted amount is truncated to a whole cent. The stage matrix aggregates counts and average probability. The conversion ratio counts closed opportunities only.

Company lookup is user-initiated, accepts an unformatted 14-character CNPJ, uses a fixed HTTPS URL and checks returned CNPJ and company name before displaying the result. It never commits remote values without the user's separate save. The demo does not contact the API automatically.

The SHA-256 fingerprint in audit records reflects entity, ID, action and UTC timestamp. It is not a cryptographic signature, and local database modification is outside the trusted boundary.
