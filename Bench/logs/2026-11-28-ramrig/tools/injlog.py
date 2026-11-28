"""Diagnosis only: the inject build in rigcheck's interpreter, an injection every pass, a minute line after pass 3
(countdown poked), and a dump asked for during the last pass. Prints every line the firmware sent."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'ramrig'))
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'ramrig'))
import rigcheck as rc
N = int(sys.argv[1])
pokes = [(p, 'injcount', 1) for p in range(2, N + 1)] + [(3, 'countdown', 1)]
sc = rc.Scenario('diag', 'inject', N, rx=[(N, ord('D'))], pokes=pokes)
R = rc.run(sc, log=print)
lines, status = rc.parse_lines(R['cpu'].tx, 'inject')
for ln in lines: print(ln)
print('seconds', round(R['seconds']))
