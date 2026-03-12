# AG2 Web Research Pipeline with Firecrawl

A multi-agent web research pipeline using [AG2](https://github.com/ag2ai/ag2) (formerly AutoGen)
and [Firecrawl](https://www.firecrawl.dev/).

Three specialist agents run in sequence via `GroupChat`:

```
searcher ──> scraper ──> reporter
   │            │            │
search_web() scrape_pages() deep_research()
(Firecrawl)  (Firecrawl)   (Firecrawl)
```

## Features

- **AG2 GroupChat** — three specialist agents with `round_robin` ordering; each runs once in sequence
- **Firecrawl tools** registered via `@register_for_llm` / `@register_for_execution` — tool description and execution are separate, independently replaceable
- **Firecrawl deep research** — premium analysis tool available to the reporter for additional depth

## Prerequisites

- [Firecrawl API key](https://www.firecrawl.dev/) (free tier works for search + scrape)
- OpenAI API key (or compatible endpoint)

## Quick Start

```bash
cd ag2-web-research
pip install -r requirements.txt
cp .env.example .env  # add FIRECRAWL_API_KEY and OPENAI_API_KEY
python main.py "Latest developments in AI agent frameworks"
```

## How It Works

1. **searcher** calls `firecrawl.search()` to find relevant pages across multiple angles of the topic
2. **scraper** reads the searcher's findings, selects the top 3 URLs, and calls `firecrawl.scrape_url()` on each
3. **reporter** synthesises all content into a structured Markdown report; may call `firecrawl.deep_research()` for additional depth

## AG2 Concepts Demonstrated

- `GroupChat` with `speaker_selection_method="round_robin"` — deterministic agent ordering
- `@register_for_llm` / `@register_for_execution` decorator pattern — LLM tool description separated from execution
- `is_termination_msg` — reporter signals pipeline completion
