"""Diagnosis only: injections with countdown ticks between them (injcount poked to 3 after each), a minute line, a
dump at the end. Prints every line sent."""
import sys, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'ramrig')); sys.path.insert(0, os.getcwd())
import rigcheck as rc
N = int(sys.argv[1]); gap = int(sys.argv[2])
pokes = [(p, 'injcount', gap) for p in range(2, N + 1, gap)] + [(4, 'countdown', 1)]
sc = rc.Scenario('diag', 'inject', N, rx=[(N, ord('D'))], pokes=pokes)
R = rc.run(sc, log=print)
lines, status = rc.parse_lines(R['cpu'].tx, 'inject')
for ln in lines: print(ln)
print('pokes', pokes, 'seconds', round(R['seconds']))
