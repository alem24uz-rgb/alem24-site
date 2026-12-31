"""The sounds of the evening video, made from nothing like all our music (Alimbek, 31 Dec 2026: better music, a better intro, more energy): news.wav (the beat), open.wav (the first 1.3 seconds and the hit), whoosh.wav, pop.wav, hit.wav."""
from music import *
def news(bpm=104, bars=16):
    b = 60 / bpm; s = b / 4; end = bars * 4 * b; L, D = np.zeros((2, int((end + 4) * SR))), np.zeros((2, int((end + 4) * SR)))      # L: music, D: drums
    ch = [[50, 57, 62, 65], [46, 53, 58, 62], [53, 57, 60, 65], [48, 55, 60, 64]]; string = lambda n, d, br: filt(saw(n, d, .06) + saw(n, d, .13), lo=160, hi=br) * env(d, .09, .25)
    def bell(n, d=.5): t = T(d); return (np.sin(2 * np.pi * hz(n) * t + 1.4 * np.exp(-t * 14) * np.sin(2 * np.pi * hz(n) * 2 * t)) + .3 * np.sin(4 * np.pi * hz(n) * t)) * np.exp(-t * 9)
    def kick(): t = T(.42); return np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t * 38)) / SR) * np.exp(-t * 9) + .12 * filt(rng.standard_normal(len(t)), lo=1500, hi=6000) * np.exp(-t * 160)
    def clap(): t = T(.3); return filt(rng.standard_normal(len(t)), lo=900, hi=6500) * (np.exp(-t * 22) + .6 * np.exp(-np.abs(t - .012) * 300))
    pat = [0, 2, 1, 2, 3, 2, 1, 2, 0, 2, 1, 2, 3, 1, 2, 1]; tune = {8: [(0, 74, 3), (3, 77, 1)], 9: [(0, 74, 2.5), (2.5, 72, 1.5)], 10: [(0, 72, 3), (3, 69, 1)], 11: [(0, 67, 2), (2, 72, 2)], 12: [(0, 74, 3), (3, 77, 1)], 13: [(0, 81, 2.5), (2.5, 77, 1.5)], 14: [(0, 79, 3), (3, 77, 1)], 15: [(0, 76, 4)]}
    for k in range(bars):
        c, at, two = ch[k % 4], k * 4 * b, k >= 8
        put(L, pad(c + [c[1] + 12], 4 * b + .5, 1500 if two else 1000, .12, .5), at, .42)
        for j in range(8): put(L, filt(saw(c[0] - 12, b / 2 * .92, .03), hi=420 if j % 2 == 0 else 300) * env(b / 2 * .92, .006, .07), at + j * b / 2, .5 if j % 2 == 0 else .36)      # the bass walks in eighths
        for j, x in enumerate(pat): put(L, bell(c[x] + 12), at + j * s, (.2 if j % 4 == 0 else .13), .45 * (-1) ** j)      # the running figure of a newsroom
        for j in (0, 1.5, 3) if two else (0, 3): put(L, pad([c[0], c[1], c[2]], .3, 2600, .006, .16), at + j * b, .34)      # short strings
        for x, n, d in tune.get(k, []): put(L, string(n, d * b + .12, 3200), at + x * b, .3); put(L, string(n - 12, d * b + .12, 2400), at + x * b, .2)
        for j in range(4):
            if j in (0, 2) or two: put(D, kick(), at + j * b, .78)
            if j in (1, 3): put(D, clap(), at + j * b, .2 if two else .13)
        for j in range(16): put(D, hat(), at + j * s, .1 if j % 4 == 2 else .045, .3 * (-1) ** j)
        if k in (7, 15): t = T(2 * b); put(D, filt(rng.standard_normal(len(t)), lo=1200, hi=9000) * (t / t[-1]) ** 3, at + 2 * b, .16)      # it breathes in before the next part
        if k in (0, 8): put(D, drum(.9), at, .7)
    t = np.arange(L.shape[1]) / SR; L *= 1 - .3 * np.exp(-(t % b) * 9)      # the music steps back a little on every beat
    L = room(L, 1.8, .26) + room(D, .9, .1); n = int(end * SR); L[:, :L.shape[1] - n] += L[:, n:].copy(); return L[:, :n]
save(news(), 'news.wav')
HIT = 1.3      # the logo comes here
O = np.zeros((2, int(3.4 * SR))); k = 0; at = 0.
while at < HIT - .03: put(O, tick(k % 2 == 0), at, .5 + .6 * at, .3 * (-1) ** k); at += .26 / (1 + (at / HIT) ** 2 * 3); k += 1      # the clock runs faster and faster
t = T(HIT); u = t / HIT; put(O, filt(rng.standard_normal(len(t)), lo=600, hi=9000) * u ** 3, 0, .4); put(O, np.sin(2 * np.pi * np.cumsum(110 * 2 ** (2 * u)) / SR) * u ** 2, 0, .3); put(O, pad([50, 57, 62], HIT, 2600, .5, .03), 0, .5)
put(O, drum(), HIT, 1.8); put(O, drum(2.), HIT, .8); put(O, filt(rng.standard_normal(int(1.6 * SR)), lo=2500) * np.exp(-T(1.6) * 3.2), HIT, .22); put(O, pad([38, 50, 57, 62, 65, 69, 74], 1.9, 3600, .006, 1.5), HIT, 1.2)
save(room(O, 1.8, .24), 'open.wav')
def one(x, f, g=.9): L = np.zeros((2, len(x))); put(L, x, 0); save(L, f, g)
t = T(.42); u = t / .42; one(filt(rng.standard_normal(len(t)), lo=900, hi=7000) * np.sin(np.pi * u ** 1.7) ** 2 + .25 * np.sin(2 * np.pi * np.cumsum(300 + 1300 * u) / SR) * np.sin(np.pi * u ** 1.7) ** 2, 'whoosh.wav')
t = T(.22); one(np.sin(2 * np.pi * np.cumsum(520 + 700 * np.exp(-t * 60)) / SR) * np.exp(-t * 26) + .3 * np.sin(2 * np.pi * 1560 * t) * np.exp(-t * 40), 'pop.wav')
one(drum(1.5), 'hit.wav')
