"""Per analysed frame: video frame, MindAR found (M), mural shown (S), error of the drawn mural and of MindAR's own guess (screen px)."""
import sys, json, numpy as np
T = np.load(sys.argv[1]); L = json.load(open(sys.argv[2])); only_bad = len(sys.argv) > 3
def scr(e, q): q = np.array(q); return np.stack([(q[:, 0] + 1) / 2 * e['cw'], (1 - q[:, 1]) / 2 * e['ch']], 1)
for e in L:
    if e['f'] >= len(T): continue
    x, y, w, h = e['box']; tr = T[e['f']] * (w / e['camW']) + [x, y]
    ed = np.hypot(*(scr(e, e['q']) - tr).mean(0)) if e.get('q') and e['vis'] else -1
    er = np.hypot(*(scr(e, e['raw']) - tr).mean(0)) if e.get('raw') else -1
    if not only_bad or ed > 60 or er > 60:
        print(f"{e['t']:7.2f} f{e['f']:4d} {'M' if e.get('mindar') else '-'}{'S' if e['vis'] else '-'} drawn {ed:6.0f} mindar {er:6.0f}")
