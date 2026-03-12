"""Unit tests for Firecrawl tool functions — no API calls."""
import os
import pytest
from unittest.mock import MagicMock, patch

os.environ.setdefault("FIRECRAWL_API_KEY", "test-key")
os.environ.setdefault("OPENAI_API_KEY", "test-key")

# Patch FirecrawlApp before importing main
with patch("firecrawl.FirecrawlApp") as mock_fc_cls:
    mock_fc = MagicMock()
    mock_fc_cls.return_value = mock_fc
    import main as ag2_main


def test_search_web_returns_formatted_results():
    ag2_main.firecrawl.search.return_value = {
        "data": [
            {"title": "Page 1", "url": "https://example.com/1", "description": "Desc 1"},
            {"title": "Page 2", "url": "https://example.com/2", "description": "Desc 2"},
        ]
    }
    result = ag2_main.search_web("test query", num_results=2)
    assert "Page 1" in result
    assert "https://example.com/1" in result
    assert "Found 2 results" in result


def test_search_web_handles_empty_results():
    ag2_main.firecrawl.search.return_value = {"data": []}
    result = ag2_main.search_web("obscure topic")
    assert "Found 0 results" in result


def test_scrape_pages_limits_to_three():
    ag2_main.firecrawl.scrape_url.reset_mock()
    ag2_main.firecrawl.scrape_url.return_value = {"markdown": "Content here"}
    ag2_main.firecrawl.scrape_url.side_effect = None
    urls = [f"https://example.com/{i}" for i in range(5)]
    ag2_main.scrape_pages(urls)
    assert ag2_main.firecrawl.scrape_url.call_count == 3  # max 3


def test_scrape_pages_handles_errors_gracefully():
    ag2_main.firecrawl.scrape_url.side_effect = Exception("Rate limited")
    result = ag2_main.scrape_pages(["https://example.com/fail"])
    assert "Rate limited" in result or "error" in result.lower()
    ag2_main.firecrawl.scrape_url.side_effect = None


def test_deep_research_returns_analysis():
    ag2_main.firecrawl.deep_research.return_value = {
        "data": {"finalAnalysis": "This is the deep analysis."}
    }
    result = ag2_main.deep_research("AI agents")
    assert "deep analysis" in result
