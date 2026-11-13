#!/usr/bin/env python3
"""Sim tests for trial-balance-validator (no server, no LLM)."""
import sys
import tb_engine as E

PASSED = 0
FAILED = []


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
    else:
        FAILED.append("%s %s" % (name, extra))


def bal():
    return [{"account": "Cash", "type": "asset", "debit": 50000, "credit": 0},
            {"account": "Capital", "type": "equity", "debit": 0, "credit": 40000},
            {"account": "Sales", "type": "income", "debit": 0, "credit": 30000},
            {"account": "Purchases", "type": "expense", "debit": 20000, "credit": 0}]


def main():
    r = E.build(E.parse_inputs({"entries": bal()}))
    check("balanced true", r["balanced"] is True)
    check("totals 70000", r["total_debit"] == 70000.0 and r["total_credit"] == 70000.0)
    check("difference 0", r["difference"] == 0)
    check("no errors", r["error_count"] == 0, str(r["errors"]))
    check("by_type asset dr 50000", r["by_type"]["asset"]["debit"] == 50000.0)
    check("by_type income cr 30000", r["by_type"]["income"]["credit"] == 30000.0)
    # transposed digits: 59000 vs 50000 -> diff 9000 divisible by 9
    bad = bal()
    bad[0]["debit"] = 59000
    r2 = E.build(E.parse_inputs({"entries": bad}))
    check("unbalanced diff 9000", r2["difference"] == 9000.0, str(r2["difference"]))
    check("divisible-by-9 hint", r2["hint"] is not None and "divisible by 9" in r2["hint"], str(r2["hint"]))
    # one-sided / both-sides / blank
    weird = [{"account": "X", "type": "asset", "debit": 100, "credit": 50},
             {"account": "Y", "type": "asset", "debit": 0, "credit": 0}]
    r3 = E.build(E.parse_inputs({"entries": weird}))
    check("both-sides flagged", any(e["kind"] == "both sides" for e in r3["errors"]))
    check("blank line flagged", any(e["kind"] == "blank line" for e in r3["errors"]))
    # suspense
    sus = bal() + [{"account": "Suspense account", "type": "asset", "debit": 9000, "credit": 0}]
    r4 = E.build(E.parse_inputs({"entries": sus}))
    check("suspense flagged", r4["suspense_count"] == 1 and any(e["kind"] == "suspense balance" for e in r4["errors"]))
    # CSV import
    rows = E.parse_csv_text("account,debit,credit,type\nCash,50000,0,asset\nCapital,0,40000,equity\n")
    check("csv parses 2 rows", len(rows) == 2 and rows[0]["account"] == "Cash", str(rows))
    r5 = E.build(E.parse_inputs({"csv_text": "account,debit,credit\nCash,100,0\nCapital,0,100\n"}))
    check("csv input balances", r5["balanced"] is True)
    # validation
    for bad_in, why in [({"entries": []}, "empty"), ({"entries": [{"account": "", "debit": 1}]}, "no account"),
                        ({"entries": [{"account": "A", "debit": -1}]}, "negative"),
                        ({"entries": [{"account": "A", "debit": 1, "type": "weird"}]}, "bad type")]:
        try:
            E.parse_inputs(bad_in)
            check("rejects " + why, False)
        except ValueError:
            check("rejects " + why, True)
    check("export has BALANCED", "BALANCED" in E.export_text(r, "md"))
    print("%d passed, %d failed" % (PASSED, len(FAILED)))
    for f in FAILED:
        print("FAIL:", f)
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
