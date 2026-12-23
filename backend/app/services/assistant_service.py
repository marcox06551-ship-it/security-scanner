"""AI Security Assistant service.

Two providers:

* `local` (default): a rule-based knowledge engine that answers common
  security questions with curated explanations. Deterministic, free, no data
  leaves the server.
* `openai`: uses the OpenAI Chat Completions API when `OPENAI_API_KEY` is set
  (and `AI_PROVIDER=openai`), with a system prompt that forbids claiming a
  scan proves a site is secure.

Every answer carries the educational disclaimer from the schemas module.
"""

from __future__ import annotations

import re
from typing import Callable

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas import AssistantAnswer

logger = get_logger(__name__)


def _tokens(text: str) -> set[str]:
    """Lowercase word tokens for lightweight keyword matching."""
    return set(re.findall(r"[a-z0-9\-]+", text.lower()))


def _csp_example() -> str:
    return (
        "Content-Security-Policy: default-src 'self'; script-src 'self' https://cdn.example.com; "
        "object-src 'none'; frame-ancestors 'self'; base-uri 'self'"
    )


def _explain_csp(question: str) -> str:
    return (
        "**Content Security Policy (CSP)** is an HTTP header you send with your pages that tells the "
        "browser exactly which sources of content are allowed — which domains may serve scripts, "
        "styles, images, frames and so on.\n\n"
        "**Why it matters:** even if an attacker manages to inject a `<script>` tag into your page "
        "(for example through a comment field), the browser refuses to run it unless the script's "
        "origin is on your allow-list. It is your second line of defence after input validation, and "
        "the primary mitigation for cross-site scripting (XSS).\n\n"
        "**Simple example** — only load code from your own site and one CDN:\n\n"
        f"```\n{_csp_example()}\n```\n\n"
        "Reading it: `default-src 'self'` means 'by default, only my own origin'; `script-src` "
        "narrows scripts to my origin plus that CDN; `object-src 'none'` bans Flash/Java objects; "
        "`frame-ancestors` stops other sites from embedding your pages (anti-clickjacking).\n\n"
        "**Practical tip:** start in report-only mode "
        "(`Content-Security-Policy-Report-Only`), watch the console for violations, then enforce. "
        "Avoid `'unsafe-inline'` and `'unsafe-eval'` — they remove most of CSP's protection."
    )


def _explain_hsts(question: str) -> str:
    return (
        "**Strict-Transport-Security (HSTS)** is a response header that tells browsers: 'from now on, "
        "only ever talk to this site over HTTPS — even if the user types http:// or clicks an http:// link.'\n\n"
        "**Why it matters:** without HSTS, the very first plain-HTTP request (or a user typing your bare "
        "domain) travels unencrypted and can be intercepted or downgraded by an attacker — a "
        "man-in-the-middle can rewrite links, inject scripts or steal cookies.\n\n"
        "**Simple example:**\n\n```\nStrict-Transport-Security: max-age=31536000; includeSubDomains; preload\n```\n\n"
        "`max-age=31536000` = remember for one year; `includeSubDomains` = every subdomain must also be "
        "HTTPS-only; `preload` = you may submit the domain to the browser-built-in HSTS preload list so "
        "even the *first* visit is protected.\n\n"
        "**Caution:** once you send HSTS with a long max-age, browsers cache it. Roll out HTTPS on every "
        "subdomain *before* enabling `includeSubDomains`, or you can lock users out of a plain-HTTP "
        "subdomain."
    )


def _explain_cookies(question: str) -> str:
    return (
        "**Cookie security attributes** control when and how browsers send cookies:\n\n"
        "* **Secure** — the cookie is only sent over HTTPS. Without it, the cookie can be captured on "
        "open Wi-Fi or by network attackers.\n"
        "* **HttpOnly** — JavaScript cannot read the cookie (`document.cookie` hides it). This blunts "
        "the impact of XSS: stolen scripts can't lift session cookies.\n"
        "* **SameSite** — controls cross-site sending. `Lax` sends the cookie only on safe top-level "
        "navigation; `Strict` never sends it cross-site; `None` allows cross-site (must be paired with "
        "Secure). SameSite is the main defence against cross-site request forgery (CSRF) for cookie "
        "sessions.\n\n"
        "**Simple example:**\n\n```\nSet-Cookie: session=abc123; Secure; HttpOnly; SameSite=Lax; Path=/\n```\n\n"
        "**Rule of thumb:** every cookie gets `Secure`; session cookies also get `HttpOnly` and "
        "`SameSite=Lax` (or `Strict` for highly sensitive apps)."
    )


def _explain_xss(question: str) -> str:
    return (
        "**Cross-Site Scripting (XSS)** happens when an attacker gets their JavaScript to run in *your* "
        "users' browsers, in your page's origin.\n\n"
        "**How it works:** if the site renders user input without escaping — say a comment that contains "
        "`<script>fetch('/api/tokens')</script>` — every visitor who loads that page executes the "
        "attacker's code with the user's credentials.\n\n"
        "**Why it's dangerous:** the injected script runs with full access to the page: it can read "
        "cookies without HttpOnly, call your APIs as the victim, rewrite the page, or log keystrokes.\n\n"
        "**Defences (in layers):**\n"
        "1. Escape output by default in your templating/framework of choice.\n"
        "2. Validate and normalise input on the server.\n"
        "3. Send a strict `Content-Security-Policy` so unexpected inline scripts cannot execute.\n"
        "4. Use `HttpOnly` cookies so stolen scripts cannot read session tokens.\n\n"
        "**Remember:** a passing header scan does not prove an app is free of XSS — it only shows the "
        "configurations that make XSS *harder* are in place."
    )


def _explain_csrf(question: str) -> str:
    return (
        "**Cross-Site Request Forgery (CSRF)** tricks a logged-in user's browser into sending a request "
        "they never intended — using cookies that are attached automatically.\n\n"
        "**How it works:** while you're logged into your bank, you visit a malicious page containing "
        "`<img src=\"https://bank.com/transfer?to=attacker&amount=1000\">`. Your browser sends the "
        "request *with your session cookie attached*, and the bank can't tell it wasn't you.\n\n"
        "**Defences:**\n"
        "1. `SameSite=Lax` or `Strict` on session cookies (the modern, primary defence).\n"
        "2. Per-session anti-CSRF tokens on state-changing forms.\n"
        "3. Verifying `Origin`/`Referer` headers server-side.\n\n"
        "The scanner flags cookies without a `SameSite` attribute as a warning for exactly this reason."
    )


def _explain_clickjacking(question: str) -> str:
    return (
        "**Clickjacking** overlays your page inside a transparent `<iframe>` on an attacker's site, so "
        "victims click buttons on *your* site while believing they're clicking something harmless.\n\n"
        "**Defences:**\n"
        "1. `Content-Security-Policy: frame-ancestors 'none'` (or `'self'`) — the modern, complete fix.\n"
        "2. `X-Frame-Options: DENY` or `SAMEORIGIN` — the legacy header most browsers still honour.\n\n"
        "The scanner checks both: if CSP already declares `frame-ancestors`, a missing "
        "`X-Frame-Options` is far less severe, but sending both is still the safest combination."
    )


def _explain_tls(question: str) -> str:
    return (
        "**TLS (Transport Layer Security)** is the cryptography behind the padlock: it encrypts traffic "
        "between your visitors and your server and proves the server is who it claims to be.\n\n"
        "**What the scanner inspects:** that a TLS session can be negotiated, that the certificate is "
        "valid (trusted chain, correct hostname, not expired), how many days remain until expiry, and "
        "the protocol version in use.\n\n"
        "**Why versions matter:** TLS 1.0/1.1 are deprecated and have known weaknesses; modern servers "
        "should negotiate TLS 1.2, ideally TLS 1.3. Weak signature hashes like SHA-1 are rejected by "
        "browsers.\n\n"
        "**Getting a certificate:** Let's Encrypt issues free, automated certificates — pair it with "
        "auto-renewal and monitoring so expiry never sneaks up on you."
    )


def _explain_score(question: str) -> str:
    return (
        "**How the SecureScan score works** — it is a transparent weighted model, no black box:\n\n"
        "* HTTPS availability + HTTP→HTTPS redirect: 20 points\n"
        "* TLS certificate health: 15 points\n"
        "* Content-Security-Policy: 12 points\n"
        "* Strict-Transport-Security: 10 points\n"
        "* X-Frame-Options: 7 points\n"
        "* X-Content-Type-Options: 7 points\n"
        "* Referrer-Policy: 7 points\n"
        "* Permissions-Policy: 7 points\n"
        "* Cookie security: 15 points\n\n"
        "Each check earns a fixed share of its allocation: PASS earns full marks, WARNING earns 40%, "
        "INFO earns 85% (informational, low impact), and MISSING/FAIL earn 0.\n\n"
        "**Ratings:** 90-100 Excellent · 75-89 Good · 50-74 Needs Improvement · 0-49 High Risk.\n\n"
        "**Important:** the score measures *configuration hygiene visible to an outsider*, not overall "
        "security. A perfect 100 says nothing about application bugs, patches or access control."
    )


def _explain_scope(question: str) -> str:
    return (
        "**What SecureScan does (and never does)**\n\n"
        "*Does:* a handful of polite, unauthenticated GET requests from the outside, exactly like a "
        "browser visiting your homepage: fetch over HTTPS, read response headers and cookies, inspect "
        "the TLS certificate, check the HTTP→HTTPS redirect, and count redirects.\n\n"
        "*Never does:* no injection, no exploitation, no brute forcing, no credential attacks, no "
        "directory brute-listing, no port scanning, no DoS — nothing intrusive.\n\n"
        "**What that means for results:** the scan only sees what an anonymous visitor sees. It cannot "
        "detect vulnerable dependencies, misconfigured backends, weak passwords, or logic bugs. Use it "
        "as a hygiene dashboard, not a penetration test. And only scan sites you own or have "
        "permission to test."
    )


def _explain_recommendations(question: str) -> str:
    return (
        "**Recommendations are prioritized by risk and ease:**\n\n"
        "* **High priority** — issues that leave basic transport security open (no HTTPS, invalid "
        "certificate, no CSP). Fix these first.\n"
        "* **Medium priority** — missing or weak headers (HSTS, X-Frame-Options, Referrer-Policy, "
        "Permissions-Policy) and cookie flags. Usually config-only changes.\n"
        "* **Low priority** — optimisations like shortening redirect chains.\n\n"
        "**A good order of attack:** HTTPS + redirects → certificate health → CSP → HSTS → cookies → "
        "remaining headers. Each one is typically a small server/CDN config change with an outsized "
        "security benefit."
    )


def _explain_headers_general(question: str) -> str:
    return (
        "**Security headers** are instructions your server sends with every response, telling browsers "
        "which defences to apply while rendering your site:\n\n"
        "* `Content-Security-Policy` — allow-list of content sources (anti-XSS).\n"
        "* `Strict-Transport-Security` — forces HTTPS going forward.\n"
        "* `X-Frame-Options` / CSP `frame-ancestors` — stops other sites framing you (anti-clickjacking).\n"
        "* `X-Content-Type-Options: nosniff` — stops browsers guessing content types.\n"
        "* `Referrer-Policy` — controls how much URL data leaves via the Referer header.\n"
        "* `Permissions-Policy` — restricts camera, microphone, geolocation and other powerful APIs.\n\n"
        "Headers are cheap: they're one-line config changes in your server, framework or CDN, yet they "
        "remove entire attack classes. That's why the score weights them heavily."
    )


def _default_answer(question: str) -> str:
    return (
        "I can explain any of these topics in depth:\n\n"
        "* **Headers** — Content Security Policy, Strict-Transport-Security, X-Frame-Options, "
        "X-Content-Type-Options, Referrer-Policy, Permissions-Policy\n"
        "* **Transport security** — HTTPS, TLS certificates, HSTS\n"
        "* **Cookies** — Secure, HttpOnly, SameSite attributes\n"
        "* **Attacks** — XSS, CSRF, clickjacking\n"
        "* **This scanner** — how the score is calculated, what the scan does and does not check, and "
        "how recommendations are prioritized\n\n"
        "Try: *\"What is Content Security Policy?\"* or *\"Why do cookies need the SameSite attribute?\"*"
    )


# Keyword-signature → answer builder, evaluated in order (most specific first).
_TOPICS: list[tuple[set[str], Callable[[str], str]]] = [
    ({"csp", "content-security-policy", "content", "security", "policy", "xss"}, _explain_csp),
    ({"hsts", "strict-transport-security", "transport", "strict", "preload"}, _explain_hsts),
    ({"cookie", "cookies", "samesite", "httponly", "secure"}, _explain_cookies),
    ({"xss", "scripting", "injection", "escape"}, _explain_xss),
    ({"csrf", "forgery"}, _explain_csrf),
    ({"clickjacking", "iframe", "framing", "frame", "x-frame-options"}, _explain_clickjacking),
    ({"tls", "ssl", "certificate", "https", "https-check"}, _explain_tls),
    ({"score", "points", "rating", "weights", "calculated", "weighted"}, _explain_score),
    ({"scan", "scanner", "scanning", "does", "safe", "intrusive", "scope"}, _explain_scope),
    ({"recommendation", "recommendations", "priority", "prioritize", "fix", "order"}, _explain_recommendations),
    ({"header", "headers"}, _explain_headers_general),
]


def answer_local(question: str) -> str:
    """Rule-based answer selection over the curated knowledge base."""
    q = _tokens(question)
    if not q:
        return _default_answer(question)
    best_topic: Callable[[str], str] | None = None
    best_score = 0
    for keywords, builder in _TOPICS:
        overlap = len(q & keywords)
        if overlap > best_score:
            best_score = overlap
            best_topic = builder
    if best_topic is None:
        return _default_answer(question)
    return best_topic(question)


def _openai_answer(question: str, scan_context: str | None) -> str | None:
    """Call OpenAI when configured; returns None when unavailable so caller can fall back."""
    settings = get_settings()
    if not settings.openai_api_key:
        return None
    try:
        from openai import OpenAI

        client = OpenAI(api_key=settings.openai_api_key)
        system = (
            "You are the SecureScan assistant, a defensive website-security educator. "
            "Explain concepts in simple language with short examples. Never claim that a scan "
            "proves a website is secure or vulnerability-free; results only reflect "
            "configuration visible to a safe, unauthenticated external check. Keep answers "
            "under 250 words and use markdown."
        )
        messages = [{"role": "system", "content": system}]
        if scan_context:
            messages.append({"role": "system", "content": f"Scan context for this conversation:\n{scan_context[:2000]}"})
        messages.append({"role": "user", "content": question})
        completion = client.chat.completions.create(
            model=settings.openai_model,
            messages=messages,  # type: ignore[arg-type]
            max_tokens=600,
            temperature=0.3,
        )
        text = completion.choices[0].message.content
        return text.strip() if text and text.strip() else None
    except Exception as exc:  # noqa: BLE001 - assistant must never break the API
        logger.warning("OpenAI assistant unavailable (%s); falling back to local answers", exc.__class__.__name__)
        return None


def ask_assistant(question: str, scan_context: str | None = None) -> AssistantAnswer:
    """Answer a security question; uses OpenAI when configured, else local knowledge."""
    settings = get_settings()
    if settings.ai_provider == "openai":
        answer = _openai_answer(question, scan_context)
        if answer is not None:
            return AssistantAnswer(answer=answer, provider="openai")
    return AssistantAnswer(answer=answer_local(question), provider="local")
