"""
Stub firecrawl and add project root to sys.path before test collection.
test_tools.py patches firecrawl.FirecrawlApp at module level, so the stub
must be in sys.modules before that file is imported.
"""
import sys
import os
from types import ModuleType
from unittest.mock import MagicMock

# Add project root so 'import main' works
parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if parent not in sys.path:
    sys.path.insert(0, parent)


def _stub_module(name: str, **attrs) -> ModuleType:
    m = ModuleType(name)
    for k, v in attrs.items():
        setattr(m, k, v)
    sys.modules[name] = m
    return m


# Stub firecrawl so patch("firecrawl.FirecrawlApp") can resolve the module
_stub_module("firecrawl", FirecrawlApp=MagicMock())
