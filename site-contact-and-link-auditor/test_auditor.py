"""Offline unit tests for site-contact-and-link-auditor."""
from __future__ import annotations

import types
import unittest
from unittest.mock import patch

import auditor


SAMPLE_HTML = """
<html>
  <body>
    <a href="/contact">Contact</a>
    <a href="https://example.com/broken">Broken</a>
    <a href="mailto:hello@example.com">Email</a>
    <a href="tel:+15555550100">Call</a>
    <form action="" method="post">
      <input type="email" name="email" />
    </form>
    <form action="http://insecure.example.com/submit" method="post">
      <input type="text" name="name" />
      <button type="submit">Send</button>
    </form>
    <form action="/api/contact" method="post">
      <input type="text" name="name" />
      <input type="submit" value="Go" />
    </form>
  </body>
</html>
"""


class FakeFirecrawl:
    def map(self, url: str, limit: int = 20):
        return types.SimpleNamespace(
            links=[
                "https://example.com/blog/post-1",
                "https://example.com/contact",
                "https://external.org/out",
            ]
        )

    def scrape(self, url: str, formats: list[str]):
        return types.SimpleNamespace(
            html=SAMPLE_HTML,
            links=["https://example.com/contact", "https://example.com/broken"],
        )


class AuditorTests(unittest.TestCase):
    def test_inspect_page_html_detects_form_defects_and_contacts(self) -> None:
        forms, links, mailto, tel = auditor.inspect_page_html("https://example.com/", SAMPLE_HTML)
        self.assertEqual(len(forms), 3)
        self.assertIn("missing_or_empty_action", forms[0].issues)
        self.assertIn("missing_submit_control", forms[0].issues)
        self.assertIn("insecure_http_form_action_on_https_page", forms[1].issues)
        self.assertEqual(forms[2].issues, [])
        self.assertEqual(mailto, ["mailto:hello@example.com"])
        self.assertEqual(tel, ["tel:+15555550100"])
        self.assertIn("https://example.com/contact", links)

    def test_prioritize_audit_urls_prefers_contact_and_same_host(self) -> None:
        ordered = auditor.prioritize_audit_urls(
            "https://example.com",
            [
                "https://example.com/blog/a",
                "https://external.org/contact",
                "https://example.com/contact",
            ],
            max_pages=2,
        )
        self.assertEqual(ordered, ["https://example.com", "https://example.com/contact"])

    def test_audit_site_flags_broken_links_and_renders_markdown(self) -> None:
        def fake_probe(url: str, timeout: float = 10.0):
            if url.endswith("/broken"):
                return 404, False, ""
            return 200, True, ""

        with patch.object(auditor, "probe_link", side_effect=fake_probe):
            report = auditor.audit_site(FakeFirecrawl(), "https://example.com", max_pages=2)

        self.assertEqual(report["summary"]["pages_audited_count"], 2)
        self.assertEqual(report["summary"]["broken_links_count"], 1)
        self.assertEqual(report["broken_links"][0]["url"], "https://example.com/broken")
        md = auditor.render_markdown(report)
        self.assertIn("## Flagged Forms", md)
        self.assertIn("## Broken Links", md)
        self.assertIn("HTTP 404", md)


if __name__ == "__main__":
    unittest.main()
