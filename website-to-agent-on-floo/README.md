# Website to Agent on Floo

A Firecrawl-powered Streamlit app, modeled on [`website-to-agent`](../website-to-agent), that extracts content from a website and creates a chat agent that answers questions about it, deployed and run on Floo.

Floo lets you create secure internal applications with your agent and runs them in production: hosting, Postgres, auth, scheduled jobs and storage, all managed through the Floo MCP server and API. This example uses Floo for hosting, secrets / env vars, and logs, so the same app that runs locally with `streamlit run` runs in production without a separate server to set up.

Floo offers a 7-day free trial.

## Features

- **Website content extraction**: Scrape a website using Firecrawl and keep the Markdown
- **AI agent creation**: Use the extracted content as the agent's knowledge source
- **Interactive chat interface**: Ask questions about the website in Streamlit
- **Hosted on Floo**: Deploys, secrets, and logs handled through Floo instead of a self-managed server

## Prerequisites

- Python 3.10+
- A Firecrawl API key: https://firecrawl.dev
- An OpenAI API key
- A Floo account and a Floo API key (`FLOO_KEY`) for deployment

## Run locally

1. Clone this repository and enter this directory:

   ```bash
   git clone https://github.com/firecrawl/firecrawl-app-examples.git
   cd firecrawl-app-examples/website-to-agent-on-floo
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set `FIRECRAWL_API_KEY` and `OPENAI_API_KEY`.

4. Start the app:

   ```bash
   streamlit run app.py
   ```

5. Open `http://localhost:8501`, enter a website URL in the sidebar, click "Create agent", then chat.

## Deploy on Floo

Floo is managed through its remote MCP server, so deployment is something you ask your agent to do:

1. Connect your agent to the Floo MCP server:
   - Endpoint: `https://api.getfloo.com/mcp` (Streamable HTTP)
   - Auth: OAuth, or `Authorization: Bearer $FLOO_KEY` with your Floo API key in the `FLOO_KEY` env var
   - Docs: https://getfloo.com/docs/guides/mcp

2. Ask your agent to create a Floo app from this directory, with `app.py` as the entry point and `requirements.txt` as the dependency file.

3. Set the app's secrets / env vars in Floo (do not commit a real `.env` file):
   - `FIRECRAWL_API_KEY`
   - `OPENAI_API_KEY`

   `FLOO_KEY` itself is a credential for your agent's MCP connection, not a runtime secret for this app.

4. Ask your agent to deploy. Floo builds and runs the app, and its logs are available through Floo. Open the deployed URL and use the app the same way as locally.

If the app later needs persistence, auth for its users, scheduled re-crawls, or file storage, those are Floo platform features (managed Postgres, sign-in, scheduled jobs, and storage) that can be added to the same app instead of moving hosts.

## How it works

1. **Content extraction**: Firecrawl scrapes the URL entered in the sidebar to Markdown.
2. **Agent creation**: The Markdown is kept as the agent's knowledge source for the session.
3. **Chat**: Questions are answered by the OpenAI model using only that extracted content, with the source URL named in its instructions.

## Acknowledgments

- [Firecrawl](https://firecrawl.dev) for web scraping
- [Floo](https://getfloo.com) for hosting this example in production
- [Streamlit](https://streamlit.io) for the web application framework
- [OpenAI](https://openai.com) for language model capabilities
