"""
Multi-agent web research pipeline using AG2 (formerly AutoGen).

Three specialist agents collaborate in a fixed sequence via GroupChat:
  searcher  — finds relevant pages via Firecrawl search
  scraper   — extracts content from top results via Firecrawl scrape
  reporter  — synthesises findings into a structured Markdown report

Tools are registered using AG2's @register_for_llm / @register_for_execution
decorator pattern, separating tool description (for the LLM) from execution.
"""
import os
from dotenv import load_dotenv
from firecrawl import FirecrawlApp
from autogen import ConversableAgent, GroupChat, GroupChatManager, UserProxyAgent

load_dotenv()

# ── Firecrawl client ───────────────────────────────────────────────────────────

firecrawl = FirecrawlApp(api_key=os.environ["FIRECRAWL_API_KEY"])

# ── LLM config ────────────────────────────────────────────────────────────────

llm_config = {
    "config_list": [{
        "model": os.getenv("LLM_MODEL", "gpt-4o-mini"),
        "api_key": os.environ["OPENAI_API_KEY"],
        "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
    }],
    "temperature": 0.3,
    "cache_seed": None,
}

# ── Tool functions ─────────────────────────────────────────────────────────────

def search_web(query: str, num_results: int = 5) -> str:
    """Search the web using Firecrawl and return top results with URLs and snippets."""
    results = firecrawl.search(query, limit=num_results)
    formatted = "\n".join(
        f"{i+1}. {r.get('title', 'No title')}\n   URL: {r.get('url', '')}\n   {r.get('description', '')}"
        for i, r in enumerate(results.get("data", []))
    )
    return f"Found {len(results.get('data', []))} results:\n\n{formatted}"


def scrape_pages(urls: list[str]) -> str:
    """Scrape and extract Markdown content from a list of URLs using Firecrawl (max 3)."""
    scraped = []
    for url in urls[:3]:
        try:
            result = firecrawl.scrape_url(url, formats=["markdown"])
            content = result.get("markdown", "")[:2000]
            scraped.append({"url": url, "content": content})
        except Exception as exc:
            scraped.append({"url": url, "error": str(exc)})
    return "\n\n".join(
        f"**{s['url']}**\n{s.get('content', s.get('error', 'No content'))}"
        for s in scraped
    )


def deep_research(topic: str) -> str:
    """Run Firecrawl deep research on a topic for comprehensive analysis."""
    result = firecrawl.deep_research(topic, max_depth=3, time_limit=60)
    return result.get("data", {}).get("finalAnalysis", "Deep research returned no analysis.")


# ── Agents ─────────────────────────────────────────────────────────────────────

searcher = ConversableAgent(
    name="searcher",
    system_message=(
        "You are a web research specialist. Use the search_web tool to find the most "
        "relevant and recent pages on the research topic. Perform at least 3 searches "
        "covering different angles. Report the URLs and key findings."
    ),
    llm_config=llm_config,
)

scraper = ConversableAgent(
    name="scraper",
    system_message=(
        "You are a content extraction specialist. Review the searcher's findings, "
        "identify the top 3 most relevant URLs, and use the scrape_pages tool to extract "
        "their full content. Summarise the key information from each page."
    ),
    llm_config=llm_config,
)

reporter = ConversableAgent(
    name="reporter",
    system_message=(
        "You are a research analyst and writer. Synthesise all findings from the searcher "
        "and scraper into a comprehensive Markdown report with:\n"
        "## Executive Summary\n"
        "## Key Findings\n"
        "## Detailed Analysis\n"
        "## Sources\n"
        "## Conclusion\n"
        "You may use the deep_research tool for additional depth on key points. "
        "End your final message with TERMINATE."
    ),
    llm_config=llm_config,
    is_termination_msg=lambda m: "TERMINATE" in (m.get("content") or ""),
)

# ── Tool registration ──────────────────────────────────────────────────────────
# @register_for_llm  — provides tool description to the agent's LLM
# @register_for_execution — provides the callable so the agent can run it

searcher.register_for_llm(name="search_web", description=search_web.__doc__)(search_web)
searcher.register_for_execution(name="search_web")(search_web)

scraper.register_for_llm(name="scrape_pages", description=scrape_pages.__doc__)(scrape_pages)
scraper.register_for_execution(name="scrape_pages")(scrape_pages)

reporter.register_for_llm(name="deep_research", description=deep_research.__doc__)(deep_research)
reporter.register_for_execution(name="deep_research")(deep_research)

# ── GroupChat ──────────────────────────────────────────────────────────────────

groupchat = GroupChat(
    agents=[searcher, scraper, reporter],
    messages=[],
    max_round=12,
    speaker_selection_method="round_robin",
)
manager = GroupChatManager(
    groupchat=groupchat,
    llm_config=llm_config,
    is_termination_msg=lambda m: "TERMINATE" in (m.get("content") or ""),
)

# ── Entry point ───────────────────────────────────────────────────────────────

def run_research(topic: str) -> None:
    user = UserProxyAgent(name="user", human_input_mode="NEVER", code_execution_config=False)
    user.initiate_chat(manager, message=f"Research this topic thoroughly: {topic}")


if __name__ == "__main__":
    import sys
    topic = " ".join(sys.argv[1:]) or "Latest developments in AI agent frameworks 2025"
    print(f"\n=== AG2 Web Research Pipeline ===\nTopic: {topic}\n")
    run_research(topic)
