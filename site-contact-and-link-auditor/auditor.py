"""Site Contact-Form & Broken-Link Auditor built on the Firecrawl v2 Python SDK.

Bring your own FIRECRAWL_API_KEY via environment or .env file.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from dotenv import load_dotenv

DEFAULT_UA = "Firecrawl-Site-Contact-Link-Auditor/1.0 (+https://firecrawl.dev)"


@dataclass
class FormFinding:
    page_url: str
    action: str
    method: str
    has_submit: bool
    input_count: int
    issues: list[str] = field(default_factory=list)


@dataclass
class LinkFinding:
    url: str
    source_pages: list[str]
    status: int | None
    ok: bool
    error: str = ""


class _PageHTMLInspector(HTMLParser):
    """Lightweight stdlib HTML inspector extracting forms, contact links, and anchors."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.forms: list[dict[str, Any]] = []
        self.hrefs: list[str] = []
        self.mailto_links: list[str] = []
        self.tel_links: list[str] = []
        self._current_form: dict[str, Any] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "").strip() for k, v in attrs}

        if tag_l == "form":
            self._current_form = {
                "action": attr_map.get("action", ""),
                "method": (attr_map.get("method") or "GET").upper(),
                "has_submit": False,
                "input_count": 0,
            }
            return

        if self._current_form is not None:
            if tag_l in {"input", "textarea", "select"}:
                input_type = attr_map.get("type", "text").lower()
                if input_type in {"submit", "image"}:
                    self._current_form["has_submit"] = True
                elif input_type != "hidden":
                    self._current_form["input_count"] += 1
            elif tag_l == "button":
                btn_type = attr_map.get("type", "submit").lower()
                if btn_type in {"", "submit"}:
                    self._current_form["has_submit"] = True

        if tag_l == "a":
            href = attr_map.get("href", "")
            if not href:
                return
            low = href.lower()
            if low.startswith("mailto:"):
                self.mailto_links.append(href)
            elif low.startswith("tel:"):
                self.tel_links.append(href)
            elif not low.startswith(("javascript:", "#")):
                self.hrefs.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "form" and self._current_form is not None:
            self.forms.append(self._current_form)
            self._current_form = None


def normalize_url(base_url: str, href: str) -> str | None:
    """Resolve a candidate href against base_url and return an http/https URL or None."""
    candidate = urljoin(base_url, href.strip())
    parsed = urlparse(candidate)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return None
    return parsed._replace(fragment="").geturl()


def inspect_page_html(page_url: str, html_text: str) -> tuple[list[FormFinding], list[str], list[str], list[str]]:
    """Inspect a scraped page's HTML for form defects, links, mailto:, and tel: targets."""
    parser = _PageHTMLInspector()
    parser.feed(html_text or "")

    parsed_page = urlparse(page_url)
    form_findings: list[FormFinding] = []
    for raw in parser.forms:
        issues: list[str] = []
        action = raw["action"]
        method = raw["method"]
        if not action:
            issues.append("missing_or_empty_action")
        elif action == "#" or action.lower().startswith("javascript:"):
            issues.append("placeholder_or_js_action")
        else:
            resolved_action = urljoin(page_url, action)
            if parsed_page.scheme == "https" and urlparse(resolved_action).scheme == "http":
                issues.append("insecure_http_form_action_on_https_page")
        if raw["input_count"] == 0:
            issues.append("no_visible_inputs")
        if not raw["has_submit"]:
            issues.append("missing_submit_control")
        form_findings.append(
            FormFinding(
                page_url=page_url,
                action=action,
                method=method,
                has_submit=raw["has_submit"],
                input_count=raw["input_count"],
                issues=issues,
            )
        )

    normalized_links: list[str] = []
    seen: set[str] = set()
    for href in parser.hrefs:
        norm = normalize_url(page_url, href)
        if norm and norm not in seen:
            seen.add(norm)
            normalized_links.append(norm)

    return form_findings, normalized_links, sorted(set(parser.mailto_links)), sorted(set(parser.tel_links))


def _extract_doc_field(doc: Any, name: str, default: Any = None) -> Any:
    """Support both Firecrawl SDK v2 document objects and plain dicts."""
    if isinstance(doc, dict):
        return doc.get(name, default)
    return getattr(doc, name, default)


def _extract_map_urls(map_result: Any) -> list[str]:
    """Extract URL strings from Firecrawl v2 map() responses."""
    raw_links: Any = map_result
    if isinstance(map_result, dict):
        raw_links = map_result.get("links") or map_result.get("urls") or []
    elif hasattr(map_result, "links"):
        raw_links = getattr(map_result, "links") or []

    urls: list[str] = []
    for item in raw_links or []:
        if isinstance(item, str):
            urls.append(item)
        elif isinstance(item, dict) and item.get("url"):
            urls.append(str(item["url"]))
        elif hasattr(item, "url") and getattr(item, "url"):
            urls.append(str(getattr(item, "url")))
    return urls


def prioritize_audit_urls(root_url: str, candidate_urls: list[str], max_pages: int) -> list[str]:
    """Pick up to max_pages same-host URLs, prioritizing homepage and contact/lead pages."""
    root_norm = normalize_url(root_url, root_url)
    if not root_norm:
        raise ValueError(f"Invalid root URL: {root_url}")
    root_host = urlparse(root_norm).netloc.lower()

    priority_keywords = ("contact", "quote", "book", "estimate", "support", "about", "demo", "pricing")
    high_priority: list[str] = []
    normal: list[str] = []
    seen = {root_norm}

    for raw in candidate_urls:
        norm = normalize_url(root_norm, raw)
        if not norm or norm in seen:
            continue
        if urlparse(norm).netloc.lower() != root_host:
            continue
        seen.add(norm)
        path_l = urlparse(norm).path.lower()
        if any(kw in path_l for kw in priority_keywords):
            high_priority.append(norm)
        else:
            normal.append(norm)

    ordered = [root_norm, *high_priority, *normal]
    return ordered[: max(1, max_pages)]


def probe_link(url: str, timeout: float = 10.0) -> tuple[int | None, bool, str]:
    """Check a single http/https URL using HEAD with GET fallback for servers rejecting HEAD."""
    headers = {"User-Agent": DEFAULT_UA}
    try:
        resp = requests.head(url, allow_redirects=True, timeout=timeout, headers=headers)
        if resp.status_code in {405, 403, 501}:
            resp = requests.get(url, allow_redirects=True, timeout=timeout, headers=headers, stream=True)
            resp.close()
        return resp.status_code, (200 <= resp.status_code < 400), ""
    except requests.RequestException as exc:
        return None, False, str(exc)


def audit_site(
    client: Any,
    root_url: str,
    *,
    max_pages: int = 8,
    max_links: int = 60,
    timeout: float = 10.0,
    skip_link_check: bool = False,
) -> dict[str, Any]:
    """Run a Firecrawl v2 map + scrape audit for contact forms and broken links."""
    discovered: list[str] = []
    try:
        map_res = client.map(root_url, limit=max(max_pages * 3, 20))
        discovered = _extract_map_urls(map_res)
    except Exception:
        discovered = []

    target_pages = prioritize_audit_urls(root_url, discovered, max_pages=max_pages)

    all_forms: list[FormFinding] = []
    all_mailto: set[str] = set()
    all_tel: set[str] = set()
    link_sources: dict[str, list[str]] = {}
    scrape_errors: list[dict[str, str]] = []

    for page_url in target_pages:
        try:
            doc = client.scrape(page_url, formats=["html", "links"])
        except Exception as exc:
            scrape_errors.append({"url": page_url, "error": str(exc)})
            continue

        html_text = _extract_doc_field(doc, "html", "") or ""
        sdk_links = _extract_doc_field(doc, "links", []) or []
        forms, html_links, mailto_list, tel_list = inspect_page_html(page_url, html_text)
        all_forms.extend(forms)
        all_mailto.update(mailto_list)
        all_tel.update(tel_list)

        for raw_link in [*html_links, *sdk_links]:
            if not isinstance(raw_link, str):
                continue
            norm = normalize_url(page_url, raw_link)
            if not norm:
                continue
            sources = link_sources.setdefault(norm, [])
            if page_url not in sources:
                sources.append(page_url)

    broken_links: list[LinkFinding] = []
    checked_count = 0
    if not skip_link_check and link_sources:
        urls_to_check = list(link_sources.keys())[: max(1, max_links)]
        checked_count = len(urls_to_check)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            future_map = {pool.submit(probe_link, u, timeout): u for u in urls_to_check}
            for fut in concurrent.futures.as_completed(future_map):
                u = future_map[fut]
                code, ok, err = fut.result()
                if not ok:
                    broken_links.append(
                        LinkFinding(url=u, source_pages=link_sources[u], status=code, ok=False, error=err)
                    )
        broken_links.sort(key=lambda item: item.url)

    forms_with_issues = [f for f in all_forms if f.issues]
    has_any_contact_path = bool(all_forms or all_mailto or all_tel)

    return {
        "root_url": root_url,
        "pages_audited": target_pages,
        "scrape_errors": scrape_errors,
        "summary": {
            "pages_audited_count": len(target_pages),
            "forms_found": len(all_forms),
            "forms_with_issues": len(forms_with_issues),
            "mailto_count": len(all_mailto),
            "tel_count": len(all_tel),
            "has_any_contact_path": has_any_contact_path,
            "links_discovered": len(link_sources),
            "links_checked": checked_count,
            "broken_links_count": len(broken_links),
        },
        "forms": [asdict(f) for f in all_forms],
        "mailto": sorted(all_mailto),
        "tel": sorted(all_tel),
        "broken_links": [asdict(b) for b in broken_links],
    }


def render_markdown(report: dict[str, Any]) -> str:
    """Format an audit report dict as concise Markdown."""
    s = report["summary"]
    lines = [
        f"# Contact-Form & Link Audit: {report['root_url']}",
        "",
        "## Summary",
        f"- Pages audited: {s['pages_audited_count']}",
        f"- Forms found: {s['forms_found']} ({s['forms_with_issues']} with issues)",
        f"- Contact links: {s['mailto_count']} mailto, {s['tel_count']} tel",
        f"- Links checked: {s['links_checked']} / {s['links_discovered']} discovered ({s['broken_links_count']} broken)",
    ]
    if not s["has_any_contact_path"]:
        lines.append("- WARNING: No HTML form, mailto:, or tel: contact path detected across audited pages.")

    flagged_forms = [f for f in report["forms"] if f["issues"]]
    if flagged_forms:
        lines.extend(["", "## Flagged Forms"])
        for f in flagged_forms:
            lines.append(
                f"- `{f['page_url']}` (method={f['method']}, action=`{f['action'] or '<empty>'}`): "
                + ", ".join(f["issues"])
            )

    if report["broken_links"]:
        lines.extend(["", "## Broken Links"])
        for b in report["broken_links"]:
            status_txt = f"HTTP {b['status']}" if b["status"] is not None else f"ERR: {b['error']}"
            lines.append(f"- `{b['url']}` -> {status_txt} (linked from {', '.join(b['source_pages'][:3])})")

    if report["scrape_errors"]:
        lines.extend(["", "## Scrape Errors"])
        for err in report["scrape_errors"]:
            lines.append(f"- `{err['url']}`: {err['error']}")

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = argparse.ArgumentParser(
        description="Audit a website for contact-form defects and broken links using Firecrawl v2."
    )
    parser.add_argument("url", help="Target website URL (e.g. https://example.com)")
    parser.add_argument("--max-pages", type=int, default=8, help="Max same-host pages to scrape (default: 8)")
    parser.add_argument("--max-links", type=int, default=60, help="Max unique links to probe (default: 60)")
    parser.add_argument("--timeout", type=float, default=10.0, help="Per-link HTTP timeout seconds (default: 10)")
    parser.add_argument("--format", choices=("md", "json"), default="md", help="Output format (default: md)")
    parser.add_argument("--skip-link-check", action="store_true", help="Skip live HTTP probing of discovered links")
    args = parser.parse_args(argv)

    api_key = os.getenv("FIRECRAWL_API_KEY", "").strip()
    if not api_key:
        print("Error: FIRECRAWL_API_KEY is not set. Add it to your environment or .env file.", file=sys.stderr)
        return 2

    from firecrawl import Firecrawl

    client = Firecrawl(api_key=api_key)
    report = audit_site(
        client,
        args.url,
        max_pages=args.max_pages,
        max_links=args.max_links,
        timeout=args.timeout,
        skip_link_check=args.skip_link_check,
    )

    if args.format == "json":
        print(json.dumps(report, indent=2))
    else:
        print(render_markdown(report), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
