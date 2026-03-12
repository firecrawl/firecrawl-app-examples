"""Verify GroupChat agent setup without initiating chat or LLM calls."""
import os
os.environ.setdefault("FIRECRAWL_API_KEY", "test")
os.environ.setdefault("OPENAI_API_KEY", "test")

def test_agents_created():
    from unittest.mock import patch
    with patch("firecrawl.FirecrawlApp"):
        import main as m
    assert m.searcher.name == "searcher"
    assert m.scraper.name == "scraper"
    assert m.reporter.name == "reporter"

def test_termination_condition():
    from unittest.mock import patch
    with patch("firecrawl.FirecrawlApp"):
        import main as m
    assert m.reporter._is_termination_msg({"content": "Report. TERMINATE"}) is True
    assert m.reporter._is_termination_msg({"content": "Still working"}) is False

def test_tools_registered_on_searcher():
    from unittest.mock import patch
    with patch("firecrawl.FirecrawlApp"):
        import main as m
    registered = getattr(m.searcher, "_function_map", {})
    assert "search_web" in registered

def test_groupchat_round_robin():
    from unittest.mock import patch
    with patch("firecrawl.FirecrawlApp"):
        import main as m
    assert m.groupchat.speaker_selection_method == "round_robin"
    assert [a.name for a in m.groupchat.agents] == ["searcher", "scraper", "reporter"]
