"""Speaks Karakalpak sentences: python3 voice.py lines.json OUT_FOLDER. The voice is Quyashbek/karakalpak-omnivoice (Apache 2.0, New Uzbekistan University).
Built with Higgs Materials licensed from Boson AI USA, Inc., Copyright Boson AI USA, Inc., All Rights Reserved and Meta Llama 3 licensed under the Meta Llama 3 Community License, Copyright Meta Platforms, Inc., All Rights Reserved."""
import json, os, re, sys, time
import numpy as np, soundfile as sf, torch
HERE = os.path.dirname(os.path.abspath(__file__))
SAID = "Evropanıń Vega raketası kosmosqa altı radar joldasın shıǵardı. Italiyanıń Avio kompaniyası Francuz Gvianasındaǵı kosmodromnan Vega raketasın ushırdı. Ol Italiyanıń baǵdarlamasına tiyisli altı joldastı orbitaǵa alıp shıqtı."      # what is said in voice.flac
def pauses(x, sr):
    """How many times the voice stops inside a sentence for 0.16 seconds or longer."""
    h = int(sr * .01); r = np.sqrt([np.mean(x[i:i + h * 2] ** 2) for i in range(0, len(x) - h * 2, h)]); q = np.append(r < r.max() * .045, False); n = run = 0
    on = np.flatnonzero(~q[:-1]); a, b = (on[0], on[-1]) if len(on) else (0, 0)
    for i in range(a, b + 1):
        if q[i]: run += 1
        else: n += run >= 16; run = 0
    return n
def speak(lines, out, ref=HERE + '/voice.flac', said=SAID, steps=16, seeds=(42, 7, 99), strict=False, only=None):
    from omnivoice import OmniVoice
    import inspect
    m = OmniVoice.from_pretrained('Quyashbek/karakalpak-omnivoice', dtype=torch.float32)
    wav = '/tmp/ref.wav'; a, sr = sf.read(ref); sf.write(wav, a, sr)
    for k, text in enumerate(lines):
        if only is not None and k not in only: continue
        best = None
        for seed in seeds:      # a sentence that is much too short or too long is said again; strict: also one with a stop in the wrong place
            torch.manual_seed(seed); t = time.time(); a = m.generate(text=text, ref_audio=wav, ref_text=said, num_step=steps)
            x = np.asarray(a[0].cpu() if hasattr(a[0], 'cpu') else a[0]).squeeze().astype('float32'); d = len(x) / m.sampling_rate; rate = len(text) / max(d, .1)
            print(f'{k} {d:.1f}s in {time.time() - t:.0f}s, {rate:.1f} letters a second', flush=True)
            more = max(0, pauses(x, m.sampling_rate) - len(re.findall(r'[,.!?:;]\s', text))) if strict else 0; bad = (not 9 < rate < 22, more, abs(rate - 15))
            if best is None or bad < best[1]: best = (x, bad)
            if not bad[0] and not more: break
        x = best[0]; sf.write(f'{out}/s{k}.wav', x / max(abs(x).max(), 1e-4) * .92, m.sampling_rate)
if __name__ == '__main__': os.makedirs(sys.argv[2], exist_ok=True); speak(json.load(open(sys.argv[1])), sys.argv[2])
