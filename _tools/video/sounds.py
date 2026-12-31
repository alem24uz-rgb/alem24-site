"""The evening music, played by real recorded instruments (FluidR3 GM by Frank Wen, MIT licence). The tune is our own. Needs fluidsynth and mido; run by hand, the results are the .ogg files here (whoosh.ogg: our own filtered noise). Alimbek asked for professional music on 31 Dec 2026."""
import mido, subprocess, numpy as np, wave, sys
SR = 48000; BPM = 120; B = 60 / BPM; SF = '/usr/share/sounds/sf2/FluidR3_GM.sf2'; rng = np.random.default_rng(7)
def play(notes, prog, dur, drum=False, vol=110):
    """notes: (start in beats, note, length in beats, strength). One instrument, recorded alone."""
    m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t); t.append(mido.MetaMessage('set_tempo', tempo=int(B * 1e6))); ch = 9 if drum else 0; ev = []
    if not drum: t.append(mido.Message('program_change', channel=ch, program=prog))
    t.append(mido.Message('control_change', channel=ch, control=7, value=vol)); t.append(mido.Message('control_change', channel=ch, control=91, value=0)); t.append(mido.Message('control_change', channel=ch, control=93, value=0))
    for a, n, l, v in notes:
        a = max(0, a + rng.normal(0, .006)); v = int(np.clip(v + rng.normal(0, 4), 1, 127)); ev += [(a, 1, n, v), (a + l, 0, n, 0)]      # nobody plays like a machine
    last = 0
    for a, on, n, v in sorted(ev): k = round(a * 480); t.append(mido.Message('note_on' if on else 'note_off', channel=ch, note=n, velocity=v, time=k - last)); last = k
    m.save('x.mid'); subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '.5', '-r', str(SR), '-F', 'x.wav', SF, 'x.mid'], check=True, capture_output=True)
    w = wave.open('x.wav'); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).T / 32768; n = int(dur * SR); y = np.zeros((2, n)); k = min(n, x.shape[1]); y[:, :k] = x[:, :k]; return y
def eq(L, lo=None, hi=None, bell=None):
    f = np.fft.rfftfreq(L.shape[1], 1 / SR); g = np.ones_like(f)
    if lo: g /= np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    if hi: g /= np.sqrt(1 + (f / hi) ** 4)
    if bell: c, q, db = bell; g *= 10 ** (db / 20 * np.exp(-(np.log2(np.maximum(f, 1) / c) / q) ** 2))
    return np.fft.irfft(np.fft.rfft(L) * g, L.shape[1])
def hall(L, d=2.2, g=.3, pre=.018):
    n = int(d * SR); t = np.arange(n) / SR; m = L.shape[1] + n + SR // 10; out = L.copy()
    for c in (0, 1):
        h = eq((rng.standard_normal(n) * np.exp(-t * 6.9 / d))[None], 220, 5200)[0]; h[:int(pre * SR)] = 0; h /= np.sqrt((h ** 2).sum()); out[c] += g * np.fft.irfft(np.fft.rfft(L[c], m) * np.fft.rfft(h, m), m)[:L.shape[1]]
    return out
def norm(x, r): return x * r / max(1e-6, np.sqrt((x[:, np.abs(x).max(0) > 1e-3] ** 2).mean()))
def pan(x, p): m = x.mean(0); return x * .5 + np.stack([m * (1 - max(0, p)), m * (1 + min(0, p))]) * .5
def limit(L, peak=.89):
    L = L / np.abs(L).max() * 1.6; return np.tanh(L) / np.tanh(1.6) * peak
def save(L, f):
    w = wave.open('t.wav', 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(L, -1, 1).T * 32767).astype('<i2').tobytes()); w.close(); subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', 't.wav', '-c:a', 'flac', '-sample_fmt', 's16', f], check=True)
CH = [[38, 50, 57, 62, 65, 69], [34, 46, 58, 62, 65, 70], [41, 53, 57, 60, 65, 69], [36, 48, 55, 60, 64, 67]]; CH2 = [CH[0], CH[1], [43, 55, 58, 62, 67, 70], [45, 57, 61, 64, 69, 73]]      # Dm Bb F C | Dm Bb Gm A
TUNE = [(0, 69, .5), (.5, 74, .5), (1, 77, 1.5), (2.5, 76, .5), (3, 74, 1)], [(0, 77, 1.5), (1.5, 74, .5), (2, 70, 2)], [(0, 72, .5), (.5, 77, .5), (1, 81, 1.5), (2.5, 79, .5), (3, 77, 1)], [(0, 79, 2), (2, 76, 2)], [(0, 69, .5), (.5, 74, .5), (1, 77, 1.5), (2.5, 79, .5), (3, 81, 1)], [(0, 82, 1.5), (1.5, 81, .5), (2, 77, 2)], [(0, 79, 1), (1, 77, 1), (2, 74, 1), (3, 70, 1)], [(0, 73, 2), (2, 76, 2)]
def theme(bars=16):
    V, V2, C, D, HN, TB, TI, KT, P = ([] for _ in range(9))
    for k in range(bars):
        a = k * 4; c = (CH if k % 8 < 4 else CH2)[k % 4]; two = k >= 8; up = [c[3], c[4], c[5], c[4]]
        for j in range(16): V.append((a + j / 4, (up[j % 4] + (12 if two else 0)), .17, 104 if j % 4 == 0 else 74 + 8 * (j % 2 == 0)))      # violins, short strokes
        for j in range(8): V2.append((a + j / 2, c[2] if j % 2 == 0 else c[3], .3, 92 if j % 4 == 0 else 74)); C.append((a + j / 2, c[0] + 12, .36, 108 if j in (0, 3, 6) else 84))
        for x in (0, 1.5, 3): D.append((a + x, c[0], .8, 104))
        for n in c[2:5]: P.append((a, n, 3.9, 62 if not two else 74))
        if two:
            for x, n, l in TUNE[k - 8]: HN.append((a + x, n - 12, l * .96, 102))
            for x in (0, 2.5): TB += [(a + x, n, .45, 100) for n in (c[1], c[2], c[3])]
        elif k % 2 == 0: HN += [(a, c[2], 3.6, 70), (a, c[3], 3.6, 66)]
        TI += [(a, c[0] + (12 if c[0] < 38 else 0), 1.4, 112)] + ([(a + x, c[0] + (12 if c[0] < 38 else 0), .3, 70 + 9 * i) for i, x in enumerate((3, 3.25, 3.5, 3.75))] if k % 4 == 3 else [])
        for x in (0, 1, 2, 3) if two else (0, 2): KT.append((a + x, 36, .2, 112))
        for x in (1, 3): KT.append((a + x, 40 if two else 37, .2, 98 if two else 64))
        for j in range(16): KT.append((a + j / 4, 42, .1, 66 if j % 4 == 2 else 38 + 10 * (j % 2 == 0)))
        if two and k % 4 == 3: KT += [(a + 3 + i / 4, 40, .1, 74 + i * 14) for i in range(4)]
        if k in (0, 8): KT.append((a, 49, 3, 104))
        if k in (4, 12): KT.append((a, 57, 2, 78))
    end = bars * 4 * B; d = end + 4; S = lambda n, p, r, q=0, lo=None, hi=None, bell=None, **o: pan(norm(eq(play(n, p, d, **o), lo, hi, bell), r), q)
    str_ = S(V, 48, .085, -.35, 260, 11000, (3200, .8, 4)) + S(V2, 48, .055, .1, 160, 9000) + S(C, 48, .075, .35, 60, 5000, (1400, .8, 3)) + S(D, 43, .06, .2, 35, 1800) + S(P, 49, .035, 0, 200, 6000)
    br = S(HN, 60, .085, -.15, 120, 7000, (1500, .9, 3)) + S(HN, 61, .035, .1, 200, 8500) + S(TB, 61, .05, .3, 100, 7000); ti = S(TI, 47, .075, 0, 40, 5000); kt = S(KT, 0, .085, 0, 38, 15000, drum=True)
    t = np.arange(int(d * SR)) / SR; sub = np.zeros_like(t)
    for k in range(bars): c = (CH if k % 8 < 4 else CH2)[k % 4]; i = slice(int(k * 4 * B * SR), int((k + 1) * 4 * B * SR)); u = t[i] - t[i][0]; sub[i] = np.sin(2 * np.pi * 440 * 2 ** ((c[0] + (0 if c[0] > 35 else 12) - 69) / 12) * u) * np.minimum(1, u / .03) * np.minimum(1, (u[-1] - u) / .05)
    duck = 1 - .28 * np.exp(-((t % (2 * B)) * 8)); L = hall(str_, 2.4, .34) * duck + hall(br, 2.6, .36) + hall(ti, 2.2, .3) + hall(kt, .7, .08) + .05 * sub * duck
    n = int(end * SR); L[:, :L.shape[1] - n] += L[:, n:].copy(); return limit(L[:, :n])
def sting():
    """1.3 seconds of rising strings and drums, then the hit with our four notes."""
    d = 6; h = 1.3 / B; S = lambda n, p, r, q=0, lo=None, hi=None, **o: pan(norm(eq(play(n, p, d, **o), lo, hi), r), q)
    trem = S([(0, n, h - .06, 100) for n in (57, 62, 65, 69, 74)], 44, .08, 0, 180, 9000); run = S([(h - 1.5 + i * .1875, n, .17, 80 + 5 * i) for i, n in enumerate((62, 64, 65, 67, 69, 72, 73, 74))], 48, .06, -.2, 200)
    roll = S([(i * h / 22, 47 - 12 + 3, .15, 40 + 3.6 * i) for i in range(22)], 47, .07); t = np.arange(d * SR) / SR; r = np.minimum(1, t / 1.3) ** 1.8; cut = np.where(t < 1.29, 1, np.exp(-(t - 1.29) * 30)); L = (trem + roll) * r * cut + run * cut
    cy = play([(0, 49, 3, 110)], 0, d, drum=True); m = int(1.3 * SR); rev = np.zeros_like(cy); rev[:, :m] = cy[:, :m][:, ::-1]; L += norm(rev, .05)
    hit = [(h, n, 1.6, 122) for n in (38, 50, 57, 62, 65, 69)]; four = [(h, 69, .45, 118), (h + .5, 74, .45, 118), (h + 1, 77, .45, 120), (h + 1.5, 81, 2.2, 126)]
    L += S(hit, 61, .1, 0, 60, 9000) + S(hit, 48, .09, 0, 60, 9000) + S(four, 60, .08, -.1) + S(four, 61, .06, .1) + S([(x, n + 12, l, v) for x, n, l, v in four], 48, .05, -.3) + S([(h, 38, 2, 127), (h, 50, 2, 110)], 47, .12) + S([(h, 36, 1, 127), (h, 49, 4, 120), (h, 57, 4, 90)], 0, .1, drum=True) + S([(h, 36, 2, 127)], 116, .1, 0, 30, 2500)
    x = (t - 1.3).clip(0); L += .16 * np.sin(2 * np.pi * (41 * x + 30 * (1 - np.exp(-x * 24)) / 24)) * np.exp(-x * 3) * (t > 1.3); L = hall(L, 2.8, .4); f = np.where(t < 3.6, 1, np.exp(-(t - 3.6) * 2)); return limit(L * f)
def last():
    """The end: the four notes once more, and it closes in bright D major."""
    d = 7; S = lambda n, p, r, q=0, lo=None, hi=None, **o: pan(norm(eq(play(n, p, d, **o), lo, hi), r), q); h = .9 / B
    four = [(h, 69, .45, 112), (h + .5, 74, .45, 114), (h + 1, 78, .45, 116), (h + 1.5, 81, 3.5, 122)]; end = [(h + 1.5, n, 3.5, 112) for n in (38, 50, 57, 62, 66, 69)]
    L = S([(0, n, h + 1.4, 84) for n in (57, 62, 66)], 44, .04, 0, 200) + S(four, 60, .09, -.1) + S(four, 61, .05, .1) + S(end, 48, .09) + S(end, 61, .07) + S([(h + 1.5, 38, 2, 124), *[(h + .75 + i / 8, 38, .1, 60 + 8 * i) for i in range(6)]], 47, .1) + S([(h + 1.5, 36, 1, 120), (h + 1.5, 49, 4, 112)], 0, .08, drum=True)
    t = np.arange(d * SR) / SR; return limit(hall(L, 2.8, .4) * np.where(t < 4.2, 1, np.exp(-(t - 4.2) * 2.2)))
def ding(n):
    d = 1.6; x = norm(play([(0, n, .5, 104)], 9, d), .07) + .5 * norm(play([(0, n - 12, .5, 90)], 12, d), .07) + .7 * norm(eq(play([(0, 76, .1, 90)], 0, d, drum=True), 500), .03); L = hall(x, 1.2, .2); return L / np.abs(L).max() * .8
def boom():
    d = 2.4; x = norm(play([(0, 38, 1.5, 124)], 47, d), .1) + norm(play([(0, 36, 1.5, 124)], 116, d), .09) + norm(play([(0, n, .5, 116) for n in (50, 57, 62)], 61, d), .06) + .5 * norm(play([(0, 57, 2, 80)], 0, d, drum=True), .05); L = hall(x, 2, .3); return L / np.abs(L).max() * .85
if __name__ == '__main__':
    save(theme(), 'theme.flac'); save(sting(), 'sting.flac'); save(last(), 'last.flac'); [save(ding(n), f'ding{i}.flac') for i, n in enumerate((86, 89, 93, 98))]; save(boom(), 'boom.flac')
