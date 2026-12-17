---
title: Folio PDF Chat
colorFrom: yellow
colorTo: red
sdk: docker
app_port: 7860
---

# Folio | Chat with a PDF

Upload a text-based PDF and ask a question in the same message. Folio uses LangChain and LangGraph to search the document, check the returned quotations and retry once if necessary. The entire interface uses native Streamlit components. No JavaScript project, API server, external vector database or embedding API is required.

![Folio upload and first question](docs/welcome.png)

## Run locally

Use Python 3.12. From the project root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

On Windows PowerShell, use `.venv\Scripts\Activate.ps1` and `Copy-Item .env.example .env` instead of the activation and copy commands above.

Set **XAI_API_KEY** in your local `.env` to an [xAI Grok API key](https://docs.x.ai/developers/grok-4-7). This is Grok, not Groq. Never commit your key. Launch the app:

```bash
python -m streamlit run app.py
```

Open the local URL printed by Streamlit. Select **Try a sample**, then ask “How many students can be on a team?” and click **Page 1**. Try “What is the Wi-Fi password?” to see the insufficient evidence response. Upload and preview work without a key; answering questions requires a configured provider.

![Chat with references to two different pages](docs/chat.png)

## Switch models

All model configuration lives in [provider.py](provider.py). Restart Streamlit after changing environment settings.

- **Grok:** only `XAI_API_KEY` is required. The default is `grok-4.7` at `https://api.x.ai/v1` using the Responses API. Override `LLM_MODEL` to use a different model available to your xAI account.
- **Other OpenAI-compatible endpoints:** set the following variables in the same environment. Select `chat` for Chat Completions or `responses` for the Responses API. The custom URL must include the API version path when required. The app will never fall back to your Grok key for a custom URL.
- **Other APIs:** install the provider's LangChain integration and replace only `get_model()` in [provider.py](provider.py). Return a LangChain chat model that can follow the JSON instructions in [agent.py](agent.py). The retrieval code and UI stay unchanged.

```dotenv
LLM_BASE_URL=https://api.openai.com/v1
LLM_API_KEY=your-provider-key
LLM_MODEL=gpt-4.1-mini
LLM_API=chat
```

## How it works

1. [app.py](app.py) keeps one PDF and its conversation in Streamlit session state. **New chat** resets both.
2. [document.py](document.py) extracts selectable text with PDFium. LangChain splits the text into overlapping chunks that never cross page boundaries. A local BM25+ index ranks chunks by keyword relevance. Overview questions sample across long documents.
3. [agent.py](agent.py) sends up to eight excerpts, the question and up to three recent turns to the model. A LangGraph conditional edge either accepts an answer with matching quotes or runs one more search, optionally using rewritten keywords. No web search or external tools are available to the model.
4. Folio checks that each source quotation occurs on the cited page in the retrieved text, ignoring whitespace differences. If evidence is still missing, it declines to answer. Click a page button to compare the quote with the page image.

Matching a quote does not guarantee that the model interpreted it correctly. Keyword search may miss synonyms. Summaries of long PDFs are based on sampled passages, not a complete page-by-page reading. Image-only scans require OCR first. The limits are 20 MB, 300 pages and 1 million extracted characters.

## Hugging Face Spaces (optional, later)

Create a [Docker Space](https://huggingface.co/docs/hub/en/spaces-sdks-docker). Copy the project including the README metadata, Dockerfile, assets and `.streamlit/config.toml` to its root. Add `XAI_API_KEY` under **Settings → Secrets**; never upload `.env`. The Dockerfile runs Streamlit as a non-root user on port 7860. If a browser blocks uploads inside the embedded Space, open the app directly in a new tab.

The app keeps files in server memory rather than writing uploads to a database. The configured model provider receives the question, recent chat context and excerpts, which can include an entire short document. Do not upload confidential PDFs without checking provider policies. Keep the Space private unless you intend to pay for other people's usage. The default 10 questions per minute per session (`QUESTIONS_PER_MINUTE`) is not a global spending limit. Set provider-side limits and add access controls before public use.

## Offline tests

```bash
python -m unittest -v
```

These tests use the bundled fictional hackathon PDF and a fake model. They cover PDF parsing, page rendering, ranking, retry routing, rejection of incorrect citations and model configuration without API calls.
