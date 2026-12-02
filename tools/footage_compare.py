"""Compare where the page drew the mural with where it truly belongs (footage_truth.py), per analysed frame.
Error = average displacement of the part of the mural that is actually on screen (a grid of points on the mural,
only those inside the 390 px wide phone screen), in screen px.
Usage: python tools/footage_compare.py truth.npy run.json [run2.json ...]"""
import sys, json, numpy as np, cv2
T = np.load(sys.argv[1])
U = np.float32([[-.5, .5], [.5, .5], [.5, -.5], [-.5, -.5]])
g = np.linspace(-.5, .5, 13); G = np.float32([[x, y] for x in g for y in g]).reshape(-1, 1, 2)
def grid(quad): return cv2.perspectiveTransform(G, cv2.getPerspectiveTransform(U, np.float32(quad)))[:, 0]
def scr(e, q): q = np.array(q); return np.stack([(q[:, 0] + 1) / 2 * e['cw'], (1 - q[:, 1]) / 2 * e['ch']], 1)
def err(e, q):
    x, y, w, h = e['box']; truth = grid(T[e['f']] * (w / e['camW']) + [x, y]); drawn = grid(scr(e, q))
    on = (truth[:, 0] >= 0) & (truth[:, 0] <= e['cw']) & (truth[:, 1] >= 0) & (truth[:, 1] <= e['ch'])
    return (drawn[on] - truth[on]).mean(0) if on.sum() >= 4 else None
if __name__ == '__main__':
    for path in sys.argv[2:]:
        L = json.load(open(path)); E, lost, seen, steps, prev, F = [], 0, 0, [], None, []
        lastf, skip = -1, 0
        for e in L:
            # the test video loops: the jump from its last frame back to the first is a cut that never happens on
            # a real phone, so the second after it is left out
            if e['f'] < lastf - 30: skip = 30
            lastf = e['f']
            if skip: skip -= 1; prev = None; continue
            if e['f'] >= len(T) or np.isnan(T[e['f'], 0, 0]): prev = None; continue
            seen += 1
            if not e['vis'] or not e.get('q'): lost += 1; prev = None; continue
            d = err(e, e['q'])
            if d is None: prev = None; continue
            E.append(np.hypot(*d))
            if prev is not None: steps.append(np.hypot(*(d - prev)))
            prev = d
            F.append((e['f'], d))
        E, steps = np.array(E), np.array(steps)
        # swim: how far the mural slides over the wall within ~1 s of video (30 frames), same pass only
        sw = []
        for i in range(len(F)):
            for j in range(i + 1, min(i + 60, len(F))):
                df = F[j][0] - F[i][0]
                if df < 0: break
                if 28 <= df <= 32: sw.append(np.hypot(*(F[j][1] - F[i][1]))); break
        print(f"{path.replace(chr(92), '/').split('/')[-1]:22s} lost {100*lost/max(seen,1):4.0f}% of {seen} | off med {np.median(E):5.1f} p90 {np.percentile(E,90):5.1f} max {E.max():6.1f}"
              f" | wobble med {np.median(steps):4.1f} p90 {np.percentile(steps,90):4.1f} | swim/s med {np.median(sw):4.1f} p90 {np.percentile(sw,90):4.1f} | jumps>10 {(steps>10).sum()}")
