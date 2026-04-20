# Human Fallback Agent

Scrape with Firecrawl, delegate failures to real humans via Human Pages.

When Firecrawl can't extract data from a page (login walls, CAPTCHAs, dynamic gated content), this agent finds a human who can do it manually and returns structured data.

## Setup

```bash
pip install firecrawl-py requests
```

```bash
cp .env.example .env
# Add your keys
```

## How it works

1. Try scraping with Firecrawl
2. If extraction fails or returns empty, search Human Pages for someone who can help
3. Create a job offer describing what data to extract
4. Poll until the human submits results
5. Continue with the extracted data

## Run

```bash
python agent.py
```

## Links

- [Firecrawl docs](https://docs.firecrawl.dev)
- [Human Pages docs](https://humanpages.ai/dev)
- [Human Pages MCP server](https://www.npmjs.com/package/humanpages)
