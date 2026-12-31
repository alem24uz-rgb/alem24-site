"""Alimbek reads the script himself: one voice message, cut into sentences by listening to it (Whisper) and comparing with the script.
split(file, sentences, folder) writes s0.wav, s1.wav ... and gives None, or says what is wrong. Nothing of the recording is saved in the public repository."""
import re, subprocess
import numpy as np, soundfile as sf
import spoken
SR = 16000
MAP = dict(zip('абвгғдеёжзийклмнңоөпрстуүұўфхҳһцчшщъыіьэюяәқ', 'a b v g g d e e j z i i k l m n n o o p r s t u u u u f h h h c s s s _ i i _ e u a a k'.split())) | dict(zip('áǵıńóúqxwyц', 'agınoukhuic')) | {'ı': 'i', 'y': 'i', 'w': 'u', 'q': 'k', 'x': 'h'}
def plain(t):
    """Both alphabets and Kazakh spelling become the same few letters."""
    t = re.sub(r'\d+', lambda m: ' ' + spoken.words(m[0]) + ' ', t.lower().replace('sh', 's').replace('ch', 's')); t = ''.join(MAP.get(c, c) for c in t); return re.sub('[^a-z]', '', t)
def hear(x):
    """The words with their times."""
    from faster_whisper import WhisperModel
    parts, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(x, language='kk', word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    return [(w.word, float(w.start), float(w.end)) for p in parts for w in p.words]
def match(a, b):
    """For every letter of a: the letter of b that belongs to it, or -1 (Needleman-Wunsch)."""
    A, B = np.frombuffer(a.encode(), 'u1'), np.frombuffer(b.encode(), 'u1'); n, m = len(A), len(B); S = np.zeros((n + 1, m + 1), 'f4'); S[:, 0] = -.5 * np.arange(n + 1); S[0] = -.5 * np.arange(m + 1); j = np.arange(m + 1)
    for i in range(1, n + 1):
        r = np.maximum(S[i - 1, :-1] + np.where(B == A[i - 1], 1, -.6), S[i - 1, 1:] - .5); r = np.concatenate([[S[i, 0]], r]); S[i] = np.maximum.accumulate(r + .5 * j) - .5 * j
    out = np.full(n, -1); i, k = n, m
    while i and k:
        if abs(S[i, k] - S[i - 1, k - 1] - (1 if A[i - 1] == B[k - 1] else -.6)) < 1e-3: out[i - 1] = k - 1 if A[i - 1] == B[k - 1] else -1; i -= 1; k -= 1
        elif abs(S[i, k] - S[i - 1, k] + .5) < 1e-3: i -= 1
        else: k -= 1
    return out
def edges(m, at, hole=False):
    """Where a line begins and ends. hole: the next line is missing, so letters behind a jump were found in something else."""
    p = [at[i] for i in m if i >= 0]
    if hole and len(p) > 24:
        for i in range(len(p) - 12, len(p)):
            if p[i] - p[i - 1] > .45: p = p[:i]; break
        for i in range(12, 0, -1):
            if p[i] - p[i - 1] > .45: p = p[i:]; break
    return p[0], p[-1]
def loud(x, h=160): return np.sqrt(np.array([np.mean(x[i:i + 2 * h] ** 2) for i in range(0, max(1, len(x) - 2 * h), h)]))      # every 0.01 seconds
def clean(file):
    """DeepFilterNet (AI, free licence) takes the noise and the echo of the room away. Without it the recording stays as it is."""
    import shutil
    if not shutil.which('deep-filter'): return file
    try: subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', file, '-ac', '1', '-ar', '48000', '-c:a', 'pcm_s16le', '/tmp/dirty.wav'], check=True); subprocess.run(['deep-filter', '--pf', '-o', '/tmp/cleaned', '/tmp/dirty.wav'], check=True, capture_output=True, timeout=600); print('the noise was taken away'); return '/tmp/cleaned/dirty.wav'
    except Exception as x: print('not cleaned:', type(x).__name__); return file
def tight(y, q, hz):
    """A stop of more than 0.35 seconds inside a line becomes 0.18 seconds."""
    out, last, k = [], 0, None; f = int(.008 * hz); up = np.linspace(0, 1, f)
    for i in range(len(q) + 1):
        if i < len(q) and q[i]: k = i if k is None else k
        elif k is not None:
            if i - k > 35 and 0 < k and i < len(q): out.append(y[last:int((k + 9) * hz / 100)].copy()); last = int((i - 9) * hz / 100)
            k = None
    out.append(y[last:].copy())
    for a, b in zip(out, out[1:]): a[-f:] *= up[::-1]; b[:f] *= up
    return np.concatenate(out)
def split(file, lines, out, words=None, gone=None):
    """gone: a list. Then up to 75 of 100 lines may be missing: their numbers go into it, and those files are not written."""
    file = clean(file); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', file, '-ac', '1', '-ar', '48000', '-af', 'highpass=f=70,afftdn=nr=12:nf=-35,loudnorm=I=-18:TP=-2:LRA=7,aresample=48000', '/tmp/his.wav'], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', '/tmp/his.wav', '-ar', str(SR), '/tmp/his16.wav'], check=True); x, _ = sf.read('/tmp/his16.wav', dtype='float32'); X, hz = sf.read('/tmp/his.wav', dtype='float32')
    W = words or hear(x); b, at = '', []
    for w, s, e in W:
        t = plain(w); e = e or s + .3; b += t; at += [s + (e - s) * i / max(1, len(t)) for i in range(len(t))]
    if len(b) < 20: return 'I could not hear words in it'
    P = [plain(t) for t in lines]; M = match(''.join(P), b); k = 0; got = []
    for t in P: m = M[k:k + len(t)]; got.append(m); k += len(t)
    each = [float(np.mean(m >= 0)) for m in got]; all_ = float(np.mean(M >= 0)); print('heard:', ' '.join(f'{v:.2f}' for v in each), '| all', f'{all_:.2f}', flush=True)
    bad = [i for i, v in enumerate(each) if v < (.33 if gone is None else .58)]      # a line that is not there reaches 0.12; a line read in his own way 0.5
    split.each = each
    if bad and gone is not None and len(bad) <= .75 * len(lines): gone += bad
    elif bad: return 'I did not hear ' + ', '.join('"' + lines[i][:40] + '..."' for i in bad[:3])
    keep = [i for i in range(len(lines)) if i not in (gone or [])]; all_ = float(np.mean(np.concatenate([got[i] for i in keep]) >= 0))
    if all_ < .68: return 'the words are not the same as in the script'      # the right script reaches 0.85, a wrong one 0.55
    r = loud(x); q = r < np.percentile(r, 95) * .06; cuts = [0.]; begin = {}
    for g, j in zip(keep, keep[1:]):      # between two sentences: the longest silence near the place where the text changes
        m, n = got[g], got[j]; a, z = edges(m, at, j > g + 1)[1], edges(n, at, j > g + 1)[0]; lo, hi = int(max(0, min(a, z) - .5) * 100), int((max(a, z) + .5) * 100); best = (0, (a + z) / 2); s = None
        for i in range(lo, min(hi, len(q) - 1) + 1):
            if q[i] and i < min(hi, len(q) - 1): s = i if s is None else s
            elif s is not None: best = max(best, (i - s, (s + i) / 200)); s = None
        if j > g + 1 and z - a > .8:      # a line between them is not good: what he said there is left out
            L, k = [], None
            for t in range(int(a * 100), min(int(z * 100), len(q) - 1) + 1):
                if q[t] and t < min(int(z * 100), len(q) - 1): k = t if k is None else k
                elif k is not None: L += [(k, t)] if t - k >= 12 else []; k = None
            if len(L) > 1: begin[len(cuts)] = L[-1][1] / 100 - .1; cuts.append(max(L[0][0] / 100 + .1, cuts[-1] + .2)); continue
        cuts.append(max(best[1], cuts[-1] + .2))
    cuts.append(len(x) / SR); still = lambda i: 0 <= i and i + 12 < len(q) and q[i:i + 12].all()
    if keep[0] > 0:      # the first or the last line is missing: what stands there is left out
        t = int(edges(got[keep[0]], at, True)[0] * 100); begin[0] = next((i / 100 for i in range(t, 0, -1) if still(i)), 0)
    if keep[-1] < len(lines) - 1: t = int(edges(got[keep[-1]], at, True)[1] * 100); cuts[-1] = next((i / 100 + .1 for i in range(t, len(q)) if still(i)), cuts[-1])
    for w, (k, a, z) in enumerate(zip(keep, cuts, cuts[1:])):
        a = begin.get(w, a)
        e = np.flatnonzero(r[int(a * 100):int(z * 100)] >= np.percentile(r, 95) * .06)
        if not len(e): return f'line {k + 1} is silent'
        s, t = max(a, a + e[0] / 100 - .08), min(z, a + e[-1] / 100 + .14); y = tight(X[int(s * hz):int(t * hz)].copy(), q[int(s * 100):int(t * 100)], hz); f = int(.012 * hz); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); sf.write(f'{out}/s{k}.wav', y / max(.05, abs(y).max()) * .8, hz)
