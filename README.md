# Trial Balance Validator

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Enter ledger balances (account, debit, credit) — checks debit total = credit total, flags the difference, detects common errors (one-sided entry, transposed digits when the difference is divisible by 9, suspense balances), and lists accounts by type (assets / liabilities / income / expense). CSV import supported.

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Detection rules

- Balanced iff total debits = total credits (to the paisa).
- Difference divisible by 9 → transposed-digit hint (e.g. 540 keyed as 450).
- Round difference (1 / 10 / 100 / …) → missed or duplicated one-sided entry hint.
- A line with both debit and credit non-zero, or both zero, is flagged.
- Any account whose name contains "suspense" is flagged as a suspense balance.
- All figures come from the user's own inputs.

## Design generations

Method: main-researcher-system — Divergence → Convergence → Validation, with the
10-framework Pattern Library (Scientific Method, Design Thinking, TRIZ, First
Principles, Stage-Gate, Lean Startup, Biomimicry, Open Innovation, Osborn-Parnes
CPS, Heilmeier's Catechism). Dual-track evaluation: Sourced track (write code, run
tests, score objectively) for anything testable; Moonshot track (Heilmeier gate)
where no benchmark exists. No gut-feel architecture picks.

- **Generation 1 (divergence):** three candidate architectures — (A) server-rendered
  app + SQLite store, (B) static single page + localStorage, (C) pure CLI script.
  TRIZ contradiction: rich interactivity vs ₹0 hosting with zero backend. First
  Principles: the app is deterministic maths over user inputs — no server state is
  fundamentally required.
- **Generation 2 (convergence):** hybrid of (B)+(C), matching the existing U-STACK
  reference apps — stdlib-only Python HTTP server + pure-logic engine module +
  fully standalone client-side JS (same maths in both), localStorage + JSON file
  persistence. Stage-Gate pass: ₹0, no dependencies, deployable as a static Cloudflare
  Pages site, testable without a server.
- **Generation 3 (validation):** hardened variant — security headers (nosniff,
  SAMEORIGIN, CSP), strict input validation, all user-rendered output escaped,
  body-size cap, no secrets, no external CDN. Sourced-track validation: sim tests
  (real maths) + live-server HTTP tests, both run and passing; production-readiness
  audit applied (safe-coding-practices, code-review by hand, production-readiness
  gate: P0 = 0). Heilmeier gate: what it does, how it is done today (spreadsheets/
  manual), what is new (instant flags + exports), who cares (small-business owners),
  risks (wrong inputs → wrong outputs; mitigated by showing inputs back), cost ₹0.

### App-specific generations
- **Gen 1:** debit/credit totals and difference only.
- **Gen 2:** error detection — both-sides lines, blank lines, suspense balances, by-type subtotals.
- **Gen 3 (chosen):** Gen 2 + transposition heuristic (difference divisible by 9) + round-difference hint + CSV import. Validated by sim tests (balanced 70000/70000; transposed 54000 case, diff 9000, divisible-by-9 hint).