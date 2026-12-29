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
def loud(x, h=160): return np.sqrt(np.array([np.mean(x[i:i + 2 * h] ** 2) for i in range(0, max(1, len(x) - 2 * h), h)]))      # every 0.01 seconds
def split(file, lines, out, words=None):
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', file, '-ac', '1', '-ar', '48000', '-af', 'highpass=f=70,afftdn=nr=12:nf=-35,loudnorm=I=-18:TP=-2:LRA=7,aresample=48000', '/tmp/his.wav'], check=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', '/tmp/his.wav', '-ar', str(SR), '/tmp/his16.wav'], check=True); x, _ = sf.read('/tmp/his16.wav', dtype='float32'); X, hz = sf.read('/tmp/his.wav', dtype='float32')
    W = words or hear(x); b, at = '', []
    for w, s, e in W:
        t = plain(w); e = e or s + .3; b += t; at += [s + (e - s) * i / max(1, len(t)) for i in range(len(t))]
    if len(b) < 20: return 'I could not hear words in it'
    P = [plain(t) for t in lines]; M = match(''.join(P), b); k = 0; got = []
    for t in P: m = M[k:k + len(t)]; got.append(m); k += len(t)
    each = [float(np.mean(m >= 0)) for m in got]; all_ = float(np.mean(M >= 0)); print('heard:', ' '.join(f'{v:.2f}' for v in each), '| all', f'{all_:.2f}', flush=True)
    bad = [i for i, v in enumerate(each) if v < .33]      # a line that is not there reaches 0.12; a line read in his own way 0.5
    if bad: return 'I did not hear ' + ', '.join('"' + lines[i][:40] + '..."' for i in bad[:3])
    if all_ < .68: return 'the words are not the same as in the script'      # the right script reaches 0.85, a wrong one 0.55
    r = loud(x); q = r < np.percentile(r, 95) * .06; cuts = [0.]
    for m, n in zip(got, got[1:]):      # between two sentences: the longest silence near the place where the text changes
        a, z = at[m[m >= 0][-1]], at[n[n >= 0][0]]; lo, hi = int(max(0, min(a, z) - .5) * 100), int((max(a, z) + .5) * 100); best = (0, (a + z) / 2); s = None
        for i in range(lo, min(hi, len(q) - 1) + 1):
            if q[i] and i < min(hi, len(q) - 1): s = i if s is None else s
            elif s is not None: best = max(best, (i - s, (s + i) / 200)); s = None
        cuts.append(max(best[1], cuts[-1] + .2))
    cuts.append(len(x) / SR)
    for k, (a, z) in enumerate(zip(cuts, cuts[1:])):
        e = np.flatnonzero(r[int(a * 100):int(z * 100)] >= np.percentile(r, 95) * .06)
        if not len(e): return f'line {k + 1} is silent'
        s, t = max(a, a + e[0] / 100 - .08), min(z, a + e[-1] / 100 + .14); y = X[int(s * hz):int(t * hz)].copy(); f = int(.012 * hz); y[:f] *= np.linspace(0, 1, f); y[-f:] *= np.linspace(1, 0, f); sf.write(f'{out}/s{k}.wav', y / max(.05, abs(y).max()) * .8, hz)
