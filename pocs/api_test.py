import requests, re
requests.packages.urllib3.disable_warnings()
s = requests.Session(); s.verify = False
base = "https://admin.punepolice.gov.in"
# get session + xsrf cookie
r = s.get(base + "/LostFoundReg", timeout=15)
xsrf = s.cookies.get("XSRF-TOKEN")
print("XSRF-TOKEN cookie:", (xsrf or "")[:40], "...")
hdrs = {"X-Requested-With": "XMLHttpRequest", "Accept": "application/json",
        "Content-Type": "application/json", "X-XSRF-TOKEN": requests.utils.unquote(xsrf or "")}
payload = {"name":"SecTest User","email":"sectest@example.com","contact":"9876500000",
           "imei_no":"356938035643809","lfdate":"26-12-2026","address":"PoC Address",
           "area":"PoC Area","postal_code":"411001","police_s":"47","complaint_type":"Lost",
           "article_type":"Mobile","oldcontact":"9876500001","doc_no":""}
r2 = s.post(base + "/api/LostFoundSubmit", json=payload, headers=hdrs, timeout=15, allow_redirects=False)
print("LostFoundSubmit:", r2.status_code, r2.headers.get("Location"), r2.headers.get("Content-Type"))
print(r2.text[:400])
