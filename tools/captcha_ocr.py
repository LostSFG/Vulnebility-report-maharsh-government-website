"""Template-matching OCR for HESK GD-font captcha (light digits on dark bg)."""
import numpy as np
from PIL import Image

# Labeled training samples: (path, answer)
SAMPLES = [
    ('recon/captcha.png',       '70043'),
    ('recon/captcha2.png',      '43410'[0:5] if False else '43811'),
    ('recon/griev_captcha.png', '70034'),
    ('recon/griev_captcha2.png','43410'),
]
W, H = 16, 24  # normalized digit size

def segment(a):
    """Return list of (x0,x1) digit column-segments, filtering noise."""
    light = a > 90
    cols = light.sum(axis=0)
    segs, in_seg = [], False
    for x, c in enumerate(cols):
        if c > 1 and not in_seg: start, in_seg = x, True
        elif c <= 1 and in_seg:
            if x - start >= 4: segs.append((start, x - 1))
            in_seg = False
    if in_seg and len(segs): segs.append((start, len(cols) - 1))
    return segs

def normalize(crop):
    """Crop to bbox, resize to (W,H), return flat vector."""
    ys, xs = np.where(crop > 90)
    if len(xs) == 0: return np.zeros(W * H)
    sub = crop[ys.min():ys.max()+1, xs.min():xs.max()+1]
    img = Image.fromarray((sub > 90).astype(np.uint8) * 255).resize((W, H), Image.LANCZOS)
    return (np.array(img) > 127).astype(float).flatten()

def extractDigits(path):
    a = np.array(Image.open(path).convert('L'))
    return [normalize(a[3:37, x0:x1+1]) for x0, x1 in segment(a)]

def build_templates():
    tmpl = {}
    for path, ans in SAMPLES:
        digits = extractDigits(path)
        for d, vec in zip(ans, digits):
            tmpl.setdefault(d, []).append(vec)
    return {d: np.mean(v, axis=0) for d, v in tmpl.items()}

def classify(vec, templates):
    best, bd = None, 1e9
    for d, t in templates.items():
        dist = np.sum((vec - t) ** 2)
        if dist < bd: bd, best = dist, d
    return best

def solve(path, templates):
    return ''.join(classify(v, templates) for v in extractDigits(path))

if __name__ == '__main__':
    tmpl = build_templates()
    print("templates for digits:", sorted(tmpl.keys()))
    # leave-one-captcha-out validation
    correct = total = 0
    for i, (path, ans) in enumerate(SAMPLES):
        tr = {d: np.mean([v for j, (p, a) in enumerate(SAMPLES) if j != i for d, v in zip(a, extractDigits(p))], axis=0)
              for d in set(''.join(a for _, a in SAMPLES))}
        # rebuild per-fold templates excluding fold i
        tr = {}
        for j, (p, a) in enumerate(SAMPLES):
            if j == i: continue
            for d, vec in zip(a, extractDigits(p)):
                tr.setdefault(d, []).append(vec)
        tr = {d: np.mean(v, axis=0) for d, v in tr.items()}
        pred = solve(path, tr)
        match = sum(x == y for x, y in zip(pred, ans))
        correct += match; total += len(ans)
        print(f"  fold {path}: true={ans} pred={pred} ({match}/{len(ans)})")
    print(f"leave-one-out accuracy: {correct}/{total} = {100*correct/total:.0f}%")
