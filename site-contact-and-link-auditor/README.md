# Site Contact-Form & Broken-Link Auditor (Firecrawl v2)

A lightweight, self-contained Python CLI built with the **Firecrawl v2 API** (`firecrawl-py`) that maps a website, scrapes key pages for HTML forms and links, and flags two common production issues:

1. **Silent contact-form defects:** Forms with missing or empty `action` attributes, `#` placeholder actions, insecure `http://` POST targets on `https://` pages, missing submit controls, or sites that expose no working contact form, `mailto:`, or `tel:` path across audited pages.
2. **Broken links:** Internal and external HTTP/HTTPS links returning 4xx/5xx responses or network timeouts, checked concurrently with HEAD and automatic GET fallback.

Bring your own `FIRECRAWL_API_KEY`. No external database or SaaS account is required.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Add your Firecrawl API key to .env
```

## Usage

Audit up to 10 pages on a site and print a Markdown report:

```bash
python auditor.py https://example.com --max-pages 10
```

Output structured JSON for CI or downstream scripts:

```bash
python auditor.py https://example.com --max-pages 10 --format json
```

Skip live HTTP link probing if you only want Firecrawl form/contact inspection:

```bash
python auditor.py https://example.com --max-pages 5 --skip-link-check
```

## Running Tests

The included unit tests run completely offline without consuming Firecrawl credits:

```bash
python -m unittest discover -s . -v
```

## Attribution & Related Tools

Built with [Firecrawl](https://firecrawl.dev/) and inspired by the open-source CLI workflows maintained at [CTO Legends (`legends-firecrawl`)](https://cto-legends.com/modules/legends-firecrawl) and the free website grader at [cto-legends.com/grade](https://cto-legends.com/grade).

## License

MIT
