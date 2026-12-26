import requests, re
from rapidocr_onnxruntime import RapidOCR
requests.packages.urllib3.disable_warnings()
ocr = RapidOCR()
s = requests.Session(); s.verify = False
base = "https://admin.punepolice.gov.in"
r = s.get(base + "/login", timeout=15)
tok = re.search(r'name="_token" value="([^"]+)"', r.text).group(1)
m = re.search(r'src="(https://admin\.punepolice\.gov\.in/captcha/[^"]+)"', r.text)
cimg = s.get(m.group(1), timeout=15).content
res, _ = ocr(cimg)
cap = "".join(x[1] for x in res) if res else ""
print("captcha:", cap)
data = {"_token": tok, "email": "admin@punepolice.gov.in", "password": "admin123", "captcha": cap}
r2 = s.post(base + "/login", data=data, timeout=15, allow_redirects=False)
print("POST status:", r2.status_code, "Location:", r2.headers.get("Location"))
if r2.status_code in (301,302,303,307,308):
    r3 = s.get(r2.headers["Location"], timeout=15)
    print("GET after:", r3.status_code, r3.url)
    flash = re.findall(r'class="(?:errors|alert[^"]*)"[^>]*>(.*?)</div>', r3.text, re.S)
    print("flash:", [re.sub(r'<[^>]+>','',f).strip() for f in flash])
    # also look for any error block
    for pat in [r'text-danger[^>]*>([^<]{3,120})', r'class="errors"[^>]*>(.*?)</div>', r'<li>([^<]{5,120})</li>']:
        for mm in re.findall(pat, r3.text, re.S)[:5]:
            t = re.sub(r'<[^>]+>','',mm).strip()
            if t: print("err:", t)
