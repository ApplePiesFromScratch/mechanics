#!/usr/bin/env python3
"""check.py: every check this repo has, with a planted fault for each kind, so a pass is worth something.

  python3 tools/check.py

1. The book: every claim in every unit must hold (build_book --check).
2. The checker itself: a unit with one false claim must be reported as failing. If it is not, the checker is broken.
3. Each planted fault in relmech/ must be caught by the check it was written for, and the honest rule must pass it.
4. The word lint: no refused word outside quotes or code. A file with a refused word must be flagged.
5. The ledger: its hash chain must verify.
Exit 0 only if every line holds. Nothing here is edited to make it pass: change the model or the claim.
"""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tools"))
from fractions import Fraction

results = []
def line(name, ok):
    results.append(ok); print("%-62s %s" % (name, "ok" if ok else "FAILED"))

# 1. the book
r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_book.py"), "--check"], capture_output=True, text=True)
line("1. every claim in the book holds", r.returncode == 0)

# 2. the checker, planted
import build_book
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "plant.md")
    open(p, "w").write("# plant\n\n```check\n1 + 1 == 2\n1 + 1 == 3\n```\n")
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        claims, failed = build_book.build_unit(p, False)
line("2. a false claim planted in a unit is reported as failing", claims == 2 and len(failed) == 1 and "1 + 1 == 3" in failed[0])

# 3. the planted faults in relmech/
from relmech import planted
from relmech.core import Places
from relmech.carry import Carry
from relmech.mech import Line
from relmech.fluid import Fluid

def carry_ok():
    c = Carry(4, 3)
    for _ in range(1000): c.tick()
    return c.books()
def spring_ok():
    L = Line(); L.body("b", 5, 3); L.spring("b", "wall@0", Fraction(1, 2), 0)
    for _ in range(10): L.latch()
    return L.P.books()
def box_ok(plant):
    b = Fluid(16, 16); b.plant = plant
    for y in range(4, 12): b.poke(4, y, dmy=-40); b.poke(11, y, dmy=40)
    for _ in range(300): b.latch()
    return min(b.s) >= 900 and max(b.s) <= 1100 and all(b.books())
P = Places(["stuff"]); P.put("stuff", 0, 10); honest_books = P.books(); P.assign("stuff", 0, 11)
line("3a. a value set, not traded, opens the books", honest_books and not P.books())
line("3b. `if` for `while` in a carry is caught", carry_ok() and not planted("if", carry_ok))
line("3c. a spring push with no door is caught", spring_ok() and not planted("set", spring_ok))
line("3d. fluid trades handed on together fail the range check", box_ok(None) and not box_ok("together"))
line("3e. a fluid value set from its neighbours is caught", box_ok(None) and not box_ok("set"))

# 4. the word lint, and a plant for it
import wordlint
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "plant.md"); open(p, "w").write("The network is alive.\nThe word `alive` is only named.\n")
    flags = wordlint.scan(p)
r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "wordlint.py")], capture_output=True, text=True)
line("4. no refused word in the repo; a planted one is flagged once", r.returncode == 0 and len(flags) == 1)

# 5. the ledger
r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ledger.py"), "verify"], capture_output=True, text=True)
line("5. the ledger's hash chain verifies", r.returncode == 0)

print("\n%d of %d hold" % (sum(results), len(results)))
sys.exit(0 if all(results) else 1)
