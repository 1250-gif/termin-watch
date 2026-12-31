# termin-watch

Shared read-only watcher for free slots (appointments, tickets). Never books. No personal data in this repo.

- One file per target in `jobs/`: `NAME`, `LABEL`, `UNTIL` (Europe/Berlin), `EVERY` (seconds, min/max), `check()` returning a message, `None`, or raising.
- Mail once when something opens, once after 3 failures in a row, once on recovery.
- Before handing over a new job: run the workflow with `test_mail = 1`, confirm the mails arrived and the log says `REAL <name> OK`.
