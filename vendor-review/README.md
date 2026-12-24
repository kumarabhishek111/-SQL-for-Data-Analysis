# Ledger — vendor reconciliation

Two connected portfolio demos built with AI assistance using fictional purchase orders. They run locally and require no credentials. No real invoices or payments are involved.

## Run

Use Python 3.10+ and Node 18+ with npm. In this folder run `npm ci`, then `python server.py`. Open http://127.0.0.1:8765 and leave the server running. In a second terminal run `python connector.py` to exercise the HTTP importer. Run `python -m unittest -v` for the seven database and validation tests.

### 1. Purchase order connector

A finance analyst needs to replay imports after a failure without duplicating orders. The Python client follows three JSON pages from a local mock supplier, validates positive integer INR amounts and merges records in a SQLite transaction. A bad row or repeating cursor aborts the batch. A newer revision supersedes an older order. The same revision is immutable. The SQL view separates discrepancies from balanced invoices. Absolute variance measures the total amount to investigate without letting undercharges offset overcharges.

### 2. Exception review desk

An operations reviewer needs to document why an invoice differs. The React interface requests GET /queue and filters by review status. POST /review accepts id, revision and note. A unique key prevents overwriting a review, returning 409 on stale or repeated actions. A new order revision requires a new review. Decisions persist in demo.sqlite, which stays local.

### Walkthrough

On a fresh run expect 12 orders, six exceptions and INR 3,800 absolute variance. Open invoice 104, enter a reason and save. Five open exceptions remain. Reload and select Reviewed to see the note. Replay the importer and confirm the decision survives. In two tabs try reviewing the same revision twice. The second tab should prompt a refresh.

Designed for one local reviewer. The supplier is simulated, amounts are whole rupees, and there is no user authentication. Production use would need identity, authorization, an audit retention policy, monitoring and a real supplier integration.
