import sys
from rapidocr_onnxruntime import RapidOCR
engine = RapidOCR()
result, elapse = engine(sys.argv[1])
if result:
    print(' '.join(r[1] for r in result))
else:
    print('NO_OCR')
