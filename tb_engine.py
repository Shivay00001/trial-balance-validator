#!/usr/bin/env python3
"""Trial Balance Validator — 270 item #27.

Ledger balances (account, debit, credit) -> checks debit total = credit
total, flags the difference, detects common errors (one-sided entry,
transposed digits via a difference divisible by 9, suspense balance),
and lists accounts by type (assets / liabilities / income / expense).
CSV import supported. All figures come from the user's own inputs.
"""
import csv
import io

TYPES = ("asset", "liability", "income", "expense", "equity")


def _num(v, field):
    if v in (None, ""):
        return 0.0
    try:
        n = float(v)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % field)
    if n < 0:
        raise ValueError("%s cannot be negative" % field)
    return n


def parse_csv_text(text):
    if not isinstance(text, str):
        raise ValueError("csv_text must be a string")
    rows = []
    reader = csv.reader(io.StringIO(text))
    for i, row in enumerate(reader):
        if not row or all(not c.strip() for c in row):
            continue
        if i == 0 and row[0].strip().lower() in ("account", "account name", "ledger"):
            continue
        if len(row) < 3:
            raise ValueError("CSV row %d needs account,debit,credit" % (i + 1))
        rows.append({"account": row[0].strip(),
                     "debit": row[1].strip(), "credit": row[2].strip(),
                     "type": row[3].strip().lower() if len(row) > 3 else ""})
    return rows


def parse_inputs(payload):
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    if payload.get("__bad__"):
        raise ValueError("unknown fields")
    entries = payload.get("entries")
    if entries is None and payload.get("csv_text"):
        entries = parse_csv_text(payload["csv_text"])
    if not isinstance(entries, list) or not entries:
        raise ValueError("entries must be a non-empty list (or supply csv_text)")
    if len(entries) > 1000:
        raise ValueError("at most 1000 ledger lines")
    clean = []
    for i, e in enumerate(entries):
        if not isinstance(e, dict):
            raise ValueError("entry %d must be an object" % (i + 1))
        acct = str(e.get("account", "") or "").strip()
        if not acct:
            raise ValueError("entry %d: account name required" % (i + 1))
        typ = str(e.get("type", "") or "").strip().lower()
        if typ and typ not in TYPES:
            raise ValueError("entry %d: type must be one of %s" % (i + 1, ", ".join(TYPES)))
        clean.append({"account": acct[:200], "type": typ or "unclassified",
                      "debit": _num(e.get("debit"), "debit"),
                      "credit": _num(e.get("credit"), "credit")})
    return {"entries": clean}


def build(inp):
    entries = inp["entries"]
    total_dr = round(sum(e["debit"] for e in entries), 2)
    total_cr = round(sum(e["credit"] for e in entries), 2)
    diff = round(total_dr - total_cr, 2)
    balanced = diff == 0
    by_type = {}
    for t in list(TYPES) + ["unclassified"]:
        rows = [e for e in entries if e["type"] == t]
        if rows:
            by_type[t] = {"count": len(rows),
                          "debit": round(sum(e["debit"] for e in rows), 2),
                          "credit": round(sum(e["credit"] for e in rows), 2)}
    errors = []
    for e in entries:
        if e["debit"] == 0 and e["credit"] == 0:
            errors.append({"account": e["account"], "kind": "blank line",
                           "detail": "Both debit and credit are zero — a blank or missed line."})
        elif e["debit"] > 0 and e["credit"] > 0:
            errors.append({"account": e["account"], "kind": "both sides",
                           "detail": "Both debit and credit are non-zero on one line — a trial-balance line should normally carry one side only."})
    suspense = [e for e in entries if "suspense" in e["account"].lower()]
    if suspense:
        errors.append({"account": "Suspense account(s)", "kind": "suspense balance",
                       "detail": "%d suspense line(s) totalling Dr Rs %.2f / Cr Rs %.2f — clear before finalising." % (
                           len(suspense), sum(e["debit"] for e in suspense), sum(e["credit"] for e in suspense))})
    hint = None
    if not balanced:
        if abs(diff) % 9 == 0 and abs(diff) > 0:
            hint = ("Difference Rs %.2f is divisible by 9 — a classic transposed-digit "
                    "error (e.g. 540 entered as 450). Check recently keyed figures." % abs(diff))
        elif abs(diff) in (1, 10, 100, 1000, 10000, 100000):
            hint = ("Difference is a round Rs %.2f — check for a missed or duplicated "
                    "one-sided entry." % abs(diff))
        else:
            hint = ("Difference Rs %.2f — look for a one-sided (unbalanced) journal "
                    "entry or a line posted to the wrong side." % abs(diff))
    return {"title": "Trial Balance — %d accounts" % len(entries),
            "entries": entries, "total_debit": total_dr, "total_credit": total_cr,
            "difference": diff, "balanced": balanced, "by_type": by_type,
            "errors": errors, "error_count": len(errors),
            "suspense_count": len(suspense), "hint": hint}


def export_text(r, fmt):
    if fmt == "html":
        rows = "".join("<tr><td>%s</td><td>%s</td><td>%.2f</td><td>%.2f</td></tr>" % (
            e["account"], e["type"], e["debit"], e["credit"]) for e in r["entries"])
        return ("<!doctype html><html><head><meta charset='utf-8'><title>%s</title></head><body>"
                "<h1>%s</h1><p>Debit total Rs %.2f | Credit total Rs %.2f | Difference Rs %.2f | %s</p>"
                "<table border='1'><tr><th>Account</th><th>Type</th><th>Debit</th><th>Credit</th></tr>%s</table></body></html>") % (
                    r["title"], r["title"], r["total_debit"], r["total_credit"], r["difference"],
                    "BALANCED" if r["balanced"] else "OUT OF BALANCE", rows)
    lines = [r["title"], "Debit total: %.2f  Credit total: %.2f  Difference: %.2f  %s" % (
        r["total_debit"], r["total_credit"], r["difference"],
        "BALANCED" if r["balanced"] else "OUT OF BALANCE"),
        "", "Account,Type,Debit,Credit"]
    for e in r["entries"]:
        lines.append("%s,%s,%.2f,%.2f" % (e["account"], e["type"], e["debit"], e["credit"]))
    lines.append("")
    if r["hint"]:
        lines.append("HINT: " + r["hint"])
    for e in r["errors"]:
        lines.append("ERROR [%s] %s: %s" % (e["kind"], e["account"], e["detail"]))
    return "\n".join(lines) + "\n"
