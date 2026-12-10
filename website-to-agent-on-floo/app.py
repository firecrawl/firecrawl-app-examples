"""Website to Agent, running on Floo.

A Streamlit app modeled on ../website-to-agent: Firecrawl extracts
content from a website, and an OpenAI model answers questions about
that content in a chat interface.

Run locally:
    streamlit run app.py

On Floo, this file is the app entry point. Floo provides the hosting,
secrets / env vars, and logs; see README.md for the deploy steps.
"""

import os

import streamlit as st
from dotenv import load_dotenv
from firecrawl import FirecrawlApp
from openai import OpenAI

load_dotenv()

FIRECRAWL_API_KEY = os.environ.get("FIRECRAWL_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

st.set_page_config(page_title="Website to Agent on Floo", layout="wide")
st.title("Website to Agent on Floo")
st.subheader("Extract a website with Firecrawl and chat with an agent about it.")

if not FIRECRAWL_API_KEY or not OPENAI_API_KEY:
    st.warning(
        "Set FIRECRAWL_API_KEY and OPENAI_API_KEY first. "
        "Locally, copy .env.example to .env. On Floo, set them as app "
        "secrets / env vars (see README.md)."
    )
    st.stop()

if "website_markdown" not in st.session_state:
    st.session_state.website_markdown = ""
if "source_url" not in st.session_state:
    st.session_state.source_url = ""
if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    website_url = st.text_input("Enter website URL", placeholder="https://example.com")
    if st.button("Create agent", type="primary") and website_url:
        with st.spinner("Extracting content with Firecrawl..."):
            firecrawl = FirecrawlApp(api_key=FIRECRAWL_API_KEY)
            result = firecrawl.scrape_url(website_url, formats=["markdown"])
            # firecrawl-py returns a dict on some versions and an object
            # with a .markdown attribute on others; handle both.
            if isinstance(result, dict):
                st.session_state.website_markdown = result.get("markdown", "")
            else:
                st.session_state.website_markdown = getattr(
                    result, "markdown", ""
                ) or ""
            st.session_state.source_url = website_url
            st.session_state.messages = []
        st.success(f"Agent ready for {website_url}")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

question = st.chat_input("Ask about the website...")
if question:
    if not st.session_state.website_markdown:
        st.info("Create an agent from a website URL in the sidebar first.")
        st.stop()
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {
                "role": "system",
                "content": (
                    "Answer questions using only the website content below. "
                    f"Source: {st.session_state.source_url}\n\n"
                    f"{st.session_state.website_markdown[:12000]}"
                ),
            },
            {"role": "user", "content": question},
        ],
    )
    answer = response.choices[0].message.content or ""
    st.session_state.messages.append({"role": "assistant", "content": answer})
    with st.chat_message("assistant"):
        st.markdown(answer)
