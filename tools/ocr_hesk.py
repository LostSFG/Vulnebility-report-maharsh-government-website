import sys
import numpy as np
from PIL import Image, ImageFilter
from rapidocr_onnxruntime import RapidOCR

def decode(path):
    im = Image.open(path).convert('L')
    a = np.array(im)
    # digits are light on dark: invert
    mask = (a > 90).astype(np.uint8) * 255
    img = Image.fromarray(255 - mask)  # black digits on white
    # upscale + clean
    img = img.resize((img.width * 6, img.height * 6), Image.LANCZOS)
    img = img.filter(ImageFilter.MedianFilter(3))
    img = img.point(lambda p: 0 if p < 160 else 255)
    out = path.rsplit('.', 1)[0] + '_ocr.png'
    img.save(out)
    engine = RapidOCR()
    res, _ = engine(out)
    if not res:
        return None
    text = ''.join(r[1] for r in res)
    digits = ''.join(c for c in text if c.isdigit())
    return digits if len(digits) >= 4 else None

if __name__ == '__main__':
    print(decode(sys.argv[1]))
