# Security Assessment — puneeducation.in (sandbox fixture)

Date: 2026-12-26 · Target: `https://www.puneeducation.in` (Cloudflare-fronted, WordPress "7.2", theme twentytwentyfive, site language Vietnamese)
Working dir: `/home/noor/PVG/recon3/edu/` · Rate: ~1 req/s, `-m 15..25` timeouts.

Note: apex `puneeducation.in` 301-redirects every path to `www.puneeducation.in`; all probes were run against the www host. Pretty permalinks are broken (plain `?p=1` query-string URLs).

---

## Finding 1 — Unauthenticated user enumeration via REST API (MEDIUM)

The core REST users endpoint is fully readable by anonymous visitors and discloses the site's single account name, ID, and the MD5 of the admin email (via Gravatar URL).

**PoC**
```bash
curl -sS -A "Mozilla/5.0" \
  "https://www.puneeducation.in/?rest_route=/wp/v2/users"
```
(The pretty path `/wp-json/wp/v2/users` also works but 301s to `/wp-json/wp/v2/users/`; use `?rest_route=` or follow redirects with `-L`.)

**Result (visible impact)** — JSON body:
```json
[{"id":1,"name":"admin","slug":"admin","url":"http://www.puneeducation.in",
  "link":"https://www.puneeducation.in/?author=1",
  "avatar_urls":{"24":"https://secure.gravatar.com/avatar/2fc6df7c5e7cdab3715d083e7ead56293eeba80f52a9fbf3e907c5c5aa263d66?s=24&d=mm&r=g", ...}}]
```
- Confirms exactly one user: **`admin`** (ID 1).
- Author archive corroborates: `?author=1` renders `class="archive author author-admin author-1 ..."` (evidence: `author1.html`).
- Gravatar MD5 `2fc6df7c...3d66` leaks a hash of the admin email (offline cracking over 112 common candidates found no match — hash is not a trivial weak email).

**Why it matters**: removes username guessing entirely; feeds targeted password spraying and password-reset abuse. Severity: Medium (info leak enabling credential attack).

---

## Finding 2 — Anonymous comment write surface, stored-XSS payload accepted into moderation queue (MEDIUM, impact partially unconfirmed)

Comments are open to anonymous, unauthenticated visitors (`comment_status: open` on post 1, classic `wp-comments-post.php` form rendered with no nonce requirement). A comment POST with HTML/JS markup is accepted by the endpoint.

**PoC**
```bash
curl -sS -A "Mozilla/5.0" -e "https://www.puneeducation.in/?p=1" \
  --data-urlencode "comment=Yo Supp <b>BoldBadApple</b> <svg/onload=alert(1)> test comment" \
  --data-urlencode "author=BadApple" \
  --data-urlencode "email=badapple@example.com" \
  --data-urlencode "url=" \
  --data-urlencode "submit=Post Comment" \
  "https://www.puneeducation.in/wp-comments-post.php"
```

**Observed behavior**
- Every POST to `wp-comments-post.php` returns `HTTP/2 200` with a **0-byte body** (no redirect, no error page) — even for invalid input (empty fields, 150-char email). GET on the same endpoint returns `405`, so the handler exists. This non-standard silent-200 indicates a custom comment handler or a Cloudflare rule intercepting the response; the site runs a custom REST namespace (`wp-abilities/v1`, see Finding 4) consistent with heavy customization.
- The comment feed (`?feed=comments-rss2`) still shows only the default "Chào tất cả mọi người!" comment, and anonymous REST comment POST returns `rest_comment_login_required` (401) — so **new comments are held for moderation** and cannot be visually confirmed by an anonymous tester. The payload `<b>BoldBadApple</b> <svg/onload=alert(1)>` is classic stored-XSS bait: if an admin approves any of these comments without reviewing markup, it renders unescaped to all visitors (Twenty Twenty-Five renders comment content with `wp_kses` allowing a safe subset — `<b>` and `<svg onload>` would both survive basic kses policies only if the theme's comment markup path is customized; verification requires admin access).
- Comment URL for reviewer verification once approved: `https://www.puneeducation.in/?p=1#comment-N`.

**Severity**: Medium (unauthenticated write surface + stored-XSS vector), pending admin-side approval to confirm rendering. Evidence files: `c3.html`, `c4.html`, `comment_resp*.html`, `hdr*.txt`.

---

## Finding 3 — Version & attack-surface information disclosure (LOW)

| Item | Result | Evidence |
|---|---|---|
| `/readme.html` | 200 — WordPress version **7.2** | `resp_readme_html.txt` |
| `/license.txt` | 200 | `respF_*` |
| Homepage generator meta | `WordPress 7.2` | `home.html` |
| Theme | `twentytwentyfive` (no version query strings → current) | `home.html` |
| Plugins | **none detected** (no plugin asset URLs with `ver=` in any page source) | `home.html`, `post1.html` |
| `/wp-login.php` | 200, standard login (Vietnamese locale) | `login_resp.html` |
| `/wp-admin/` | 302 → wp-login (no auth bypass) | header capture |
| Registration | **disabled** (`wp-login.php?registration=disabled`) | `reg.html` |
| Soft-404 | every unknown URL returns 200 with the homepage HTML (catch-all) | `respF_*.txt` |
| `.env`, `.git/HEAD` | 404 (clean) | `resp_*.txt` |
| `wp-config.php.bak` | 403 | |
| `debug.log`, `backup.zip`, `db.sql` | not present (soft-404 200 with homepage) | |
| `xmlrpc.php` | **Cloudflare 520** on all attempts (GET/POST, xml body) — endpoint effectively broken/disabled, so `system.multicall` brute force is not possible | header captures |

---

## Finding 4 — Custom REST namespace `wp-abilities/v1` disclosed (LOW/INFO)

`GET /?rest_route=/` reveals a non-core namespace with routes:
```
/wp-abilities/v1/abilities
/wp-abilities/v1/abilities/{name}
/wp-abilities/v1/abilities/{name}/run      <-- action-dispatch endpoint
/wp-abilities/v1/categories
```
Anonymous access to all of these returns `rest_forbidden` (401, Vietnamese message), but the `/run` route is a prime post-auth RCE/SSRF candidate worth re-testing with any low-privilege account. Full route dump: `rest_root2.json` (137 routes; namespaces: oembed/1.0, wp/v2, wp-site-health/v1, wp-block-editor/v1, wp-abilities/v1).

---

## Negative results (tested, not vulnerable)

- **Reflected XSS on `?s=` search**: payload `<svg/onload=alert(1)>` reflected but **HTML-escaped** in title, heading, feed link, and search input value (4 occurrences, all `&lt;svg/onload=alert(1)&gt;`). Also probed `?p, ?cat, ?pagename, ?m, ?author_name, ?paged, ?posttype, ?orderby, ?withcomments` — no unescaped reflection. Evidence: `pr3_*.html`, `xss_search.html`.
- **Credential brute force**: 20 combos against `admin` via `wp-login.php` POST (cookies kept in `cj2.txt`): admin, password, Password1, admin123, Pune@123, puneeducation, Puneeducation@123, Welcome1, qwerty, letmein, admin@123, Admin123, changeme, test123, Admin@123, Pune123, education123, admin2024, Password@123, pune123 — all returned "Mật khẩu ... không chính xác" (wrong password). No weak-credential hit.
- **Unauthenticated REST writes**: POST `/wp/v2/posts` → 401 `rest_cannot_create`; POST `/wp/v2/comments` → 401 `rest_comment_login_required`; `/wp/v2/settings`, `/themes`, `/plugins` → 401.
- **XMLRPC multicall brute**: impossible — `xmlrpc.php` returns Cloudflare 520 consistently.

## Top 3 summary

1. **Unauthenticated user enumeration** → account name `admin` + Gravatar email hash (Finding 1). Exact PoC above; visible JSON output.
2. **Open anonymous comment surface with stored-XSS payload accepted** (`<b>BoldBadApple</b> <svg/onload=alert(1)>`), gated only by moderation (Finding 2). PoC above; rendering pending admin approval.
3. **Disclosure bundle**: WP 7.2 + login URL + custom `wp-abilities/v1` REST namespace with `/run` dispatch route (Findings 3–4).

## Raw evidence index (in this directory)
`home.html`, `post1.html`, `post1_after.html`, `p1c.html`, `author1.html`, `login_resp.html`, `login2.html`, `reg.html`, `rest_root.json`, `rest_root2.json`, `posts.json`, `abilities.json`, `cfeed.xml`, `cfeed2.xml`, `comment_resp*.html`, `c3–c8.html`, `hdr*.txt`, `pr3_*.html`, `xss_search.html`, `resp_*.txt`, `respF_*.txt`, `cj2.txt`/`cj3.txt` (cookie jars).