import urllib.request, urllib.error, concurrent.futures, sys

T = "https://www.pvgcoet.ac.in"
paths = """admin admin/ login login/ signin panel panel/ dashboard dashboard/ cms cms/ portal portal/ staff staff/ faculty faculty/ student students/ sso sso/ auth auth/ backend backend/ control cpanel manage management office principal registration signup register upload uploads file files api rest backup db database phpmyadmin pma test old new dev staging demo sample temp cache private hidden secret internal intranet hr payroll library exam result results admit admission enquiry query contact feedback gallery video photos events news blog about qms quiz wp-admin wp-login.php wp-register.php xmlrpc.php admin.php administrator admin1 admin.jsp admin/login.php admin/index.php login.php login.html signin.php user users account accounts member members my myaccount erp college pvg pvgedu pvgcoet site cms-admin wp cp controlpanel control-panel webmail mail email calendar filemanager downloader editor ckfinder fm elFinder elfinder.php uploadify upload.php uploader file-uploader asset assets static media images img data tmp scratch sandbox sandbox2 debug debug/ trace server-info info.php phpinfo.php php-info.php i.php test.php t.php x.php""".split()

def probe(p):
    url = f"{T}/{p}"
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) Chrome/125"})
    try:
        r = urllib.request.urlopen(req, timeout=12)
        return p, r.status, r.geturl(), len(r.read())
    except urllib.error.HTTPError as e:
        return p, e.code, e.headers.get("Location",""), 0
    except Exception as e:
        return p, "ERR", str(e)[:60], 0

with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
    for p, code, loc, size in ex.map(probe, paths):
        if code != 404:
            print(f"{code}\t{p}\t{size}\t{loc}")
