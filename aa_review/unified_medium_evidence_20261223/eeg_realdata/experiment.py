"""AA real-data application: EEG (PhysioNet eegmmidb), same judge as PR #21 bench.py.
Downloads S001R01/S001R02 EDF (ODC-By 1.0), channels C3/Cz/C4, 36-bit cap per 3x3 block.
Modes: fixed / uniform / adaptive / random. Non-destructive stream update check.
"""
import hashlib, json, math, random, statistics
from pathlib import Path
from urllib.request import urlopen
import numpy as np

LOOPS = [[0,1,4,3],[1,2,5,4],[3,4,7,6],[4,5,8,7],[0,1,2,5,8,7,6,3]]
EDGES = sorted({tuple(sorted((i,j))) for r in LOOPS for i,j in zip(r, r[1:]+r[:1])})
BASE = "https://physionet.org/files/eegmmidb/1.0.0/S001/"
FILES = ["S001R01.edf", "S001R02.edf"]
CHANNELS = ["C3", "Cz", "C4"]
CACHE = Path(__file__).parent / "data_cache"

def fetch(name):
    CACHE.mkdir(exist_ok=True)
    p = CACHE / name
    if not p.exists():
        with urlopen(BASE + name, timeout=60) as fp:
            p.write_bytes(fp.read())
    return p

def read_edf(path, wanted):
    """Minimal EDF parser. Returns dict label -> float array (physical units)."""
    raw = path.read_bytes()
    def field(off, n): return raw[off:off+n].decode('ascii', 'replace').strip()
    header_bytes = int(field(184, 8))
    n_records = int(field(236, 8))
    ns = int(field(252, 4))
    off = 256
    def fields(width):
        nonlocal off
        vals = [raw[off+i*width:off+(i+1)*width].decode('ascii','replace').strip() for i in range(ns)]
        off += width * ns
        return vals
    labels = fields(16); fields(80); fields(8)
    phys_min = [float(v) for v in fields(8)]; phys_max = [float(v) for v in fields(8)]
    dig_min = [float(v) for v in fields(8)]; dig_max = [float(v) for v in fields(8)]
    fields(80)
    nr = [int(v) for v in fields(8)]
    # normalize labels: strip trailing dots, case-insensitive match
    norm = {lab.rstrip('.').lower(): i for i, lab in enumerate(labels)}
    idx = {}
    for w in wanted:
        if w.lower() not in norm:
            raise ValueError(f"channel {w} not in {labels}")
        idx[w] = norm[w.lower()]
    data = {w: [] for w in wanted}
    pos = header_bytes
    rec_size = sum(nr) * 2
    for r in range(n_records):
        rec = raw[pos + r*rec_size: pos + (r+1)*rec_size]
        p = 0
        for i in range(ns):
            seg = np.frombuffer(rec[p:p+nr[i]*2], dtype='<i2').astype(float); p += nr[i]*2
            for w, wi in idx.items():
                if wi == i:
                    scale = (phys_max[i]-phys_min[i]) / (dig_max[i]-dig_min[i])
                    data[w].append((seg - dig_min[i]) * scale + phys_min[i])
    return {w: np.concatenate(v)[:12000] for w, v in data.items()}, labels

def decide(q, bits):
    level = max(bits); half = 1 << (level-1)
    width = [1 << (level-b) for b in bits]
    lo = [v*w for v, w in zip(q, width)]
    saved = {}; pending = []
    for i, j in EDGES:
        d = lo[j] - lo[i]; low, high = d - width[i], d + width[j]
        if low >= half: saved[i,j] = -1
        elif high <= -half: saved[i,j] = 1
        elif low >= -half and high <= half: saved[i,j] = 0
        else: pending.append((i,j))
    return saved, pending

def observe(ph, mode, rng=None):
    q = [int(v*4) for v in ph]; bits = [2]*9; previous = {}; mono_violations = 0
    while True:
        saved, pending = decide(q, bits)
        if not previous.items() <= saved.items(): mono_violations += 1
        previous = saved
        if not pending: pick = []
        elif mode == 'fixed': pick = [bits.index(2)] if sum(bits) < 36 else []
        elif mode == 'uniform': pick = list(range(9))
        elif mode == 'adaptive': pick = sorted({v for e in pending for v in e})
        elif mode == 'random': pick = [rng.choice(sorted({v for e in pending for v in e}))]
        step = 6 if mode == 'fixed' else 1
        if sum(bits) + len(pick)*step > 36: pick = []
        if not pick: break
        for i in pick:
            bits[i] += step; unit = 1 << step
            q[i] = q[i]*unit + int(ph[i]*(1 << bits[i])) % unit
    if pending: return None, sum(bits), mono_violations
    def sign(i, j): return saved[i,j] if i < j else -saved[j,i]
    return [sum(sign(i,j) for i,j in zip(r, r[1:]+r[:1])) for r in LOOPS], sum(bits), mono_violations

def blocks(x):
    F = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x, 256)[::64] * np.hanning(256))[:, 1:128]
    t, b = np.meshgrid(np.arange(0, len(F)-2, 2), np.arange(0, 125, 2), indexing='ij')
    t = t.ravel(); b = b.ravel()
    Z = np.stack([F[t+j, b+i] for i in range(3) for j in range(3)], axis=1)
    phase = ((np.angle(Z)/math.tau) % 1).tolist()
    ref = np.column_stack([np.rint(np.angle(Z[:, r[1:]+r[:1]]*Z[:, r].conj()).sum(1)/math.tau).astype(int) for r in LOOPS]).tolist()
    L, R = zip(*EDGES)
    invalid = (abs(Z).min(1) <= 1e-12) | ((math.pi - abs(np.angle(Z[:, R]*Z[:, L].conj()))).min(1) <= 1e-12)
    return phase, ref, invalid, t

def run_mode(mode, all_blocks, seed=None):
    rng = random.Random(seed) if seed is not None else None
    s = dict(n=0, correct=0, hold=0, wrong=0, undefined=0, bits=0, mono_violations=0)
    per_signal = {}
    for name, (phase, ref, invalid, t) in all_blocks.items():
        ss = dict(n=len(phase), correct=0, hold=0, wrong=0, undefined=0, bits=0)
        for i, ph in enumerate(phase):
            ans, used, mv = observe(ph, mode, rng)
            s['mono_violations'] += mv
            state = 'undefined' if invalid[i] else 'hold' if ans is None else 'correct' if ans == ref[i] and sum(ans[:4]) == ans[4] else 'wrong'
            ss[state] += 1; ss['bits'] += used
        per_signal[name] = ss
        for k in ss: s[k] += ss[k]
    s['mean_bits'] = s['bits']/s['n']; s['correct_rate'] = s['correct']/s['n']
    return s, per_signal

def main():
    all_blocks = {}; inputs = {}
    for fname in FILES:
        p = fetch(fname)
        inputs[fname] = dict(url=BASE+fname, sha256=hashlib.sha256(p.read_bytes()).hexdigest(), bytes=p.stat().st_size)
        signals, labels = read_edf(p, CHANNELS)
        for ch, x in signals.items():
            assert 512 <= len(x) <= 12000 and np.isfinite(x).all()
            all_blocks[f"{fname}:{ch}"] = blocks(x)
    results = dict(inputs=inputs, channels=CHANNELS, modes={})
    for mode in ['fixed', 'uniform', 'adaptive']:
        s, per = run_mode(mode, all_blocks)
        results['modes'][mode] = dict(summary=s, per_signal=per)
    trials = []
    for trial in range(10):
        s, _ = run_mode('random', all_blocks, seed=20261223+trial)
        trials.append(s)
    med = {k: statistics.median(t[k] for t in trials) for k in ['correct','hold','wrong','bits','mean_bits','correct_rate']}
    results['modes']['random'] = dict(summary=dict(n=trials[0]['n'], undefined=trials[0]['undefined'],
        mono_violations=sum(t['mono_violations'] for t in trials), **med), trials=trials)
    # Non-destructive stream update: time-ordered halves per signal, adaptive mode.
    changed = 0; first_half = 0; update_bits = 0; update_blocks = 0
    for name, (phase, ref, invalid, t) in all_blocks.items():
        order = sorted(range(len(phase)), key=lambda i: (int(t[i]), i))
        half = len(order)//2
        before = {}
        for i in order[:half]:
            ans, used, _ = observe(phase[i], 'adaptive')
            before[i] = (ans, used)
        first_half += half
        for i in order[half:]:
            ans, used, _ = observe(phase[i], 'adaptive')
            update_bits += used; update_blocks += 1
        for i in order[:half]:  # re-read after stream addition; must be unchanged
            ans, used, _ = observe(phase[i], 'adaptive')
            if (ans, used) != before[i]: changed += 1
    results['stream_update'] = dict(first_half_blocks=first_half, added_blocks=update_blocks,
        changed_after_addition=changed, update_bits=update_bits,
        update_mean_bits=update_bits/update_blocks)
    m = results['modes']
    results['criteria'] = dict(
        c1_adaptive_rate_gt_uniform=m['adaptive']['summary']['correct_rate'] > m['uniform']['summary']['correct_rate'],
        c2_adaptive_bits_le_uniform=m['adaptive']['summary']['mean_bits'] <= m['uniform']['summary']['mean_bits'],
        c3_wrong_zero=all(m[x]['summary']['wrong'] == 0 for x in m),
        c4_nondestructive=(changed == 0 and m['adaptive']['summary']['mono_violations'] == 0))
    out = Path(__file__).parent / 'results.json'
    out.write_text(json.dumps(results, indent=2, sort_keys=True) + '\n')
    print(json.dumps({k: v['summary'] for k, v in m.items()}, indent=2))
    print(results['stream_update']); print(results['criteria'])

if __name__ == '__main__':
    main()
