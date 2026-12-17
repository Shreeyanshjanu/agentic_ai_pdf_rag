# Adaptive AI Tutor (Python + RAG + LangChain + LangGraph + Streamlit)

An adaptive RAG-powered study assistant built entirely in Python using **Streamlit**, **LangChain**, **LangGraph**, **Qdrant**, and **SQLAlchemy**. Upload PDF/DOCX/TXT notes, chat across 4 adaptive tutoring modes with page citations, generate active-recall quizzes, and track topic confidence over time.

## Architecture

- **UI (`app.py`, `ui/`)**: Single-process multi-view **Streamlit** application (Dashboard, Adaptive Chat, Documents + Source Page Preview, Active Recall Quizzes, Progress Analytics, and Settings).
- **Orchestration (`tutor/rag_graph.py`, `tutor/quiz_graph.py`)**: **LangGraph** `StateGraph` workflows:
  - **Tutor RAG Graph**: `resolve_documents` -> `rewrite_query` -> `retrieve_context` (exact course/term lookup, sequential page scroll, or **LangChain `QdrantVectorStore`** similarity search) -> `rerank_and_format` -> `adapt_learning_state` (topic detection, LangChain structured answer evaluation, confidence decay & mode recommendation) -> `build_rag_prompt` -> `generate_answer` (live token streaming).
  - **Quiz Graph**: `sample_chunks` -> `generate_questions` (LangChain structured MCQ generation) -> `persist_quiz`.
- **Embeddings & Vector Store (`tutor/embeddings.py`, `tutor/vector_store.py`)**: Local `HuggingFaceEmbeddings` (`all-MiniLM-L6-v2`) or OpenRouter `OpenAIEmbeddings` (`openai/text-embedding-3-small`), stored in **Qdrant** (embedded local `./qdrant_data` by default, or remote server).
- **Relational Persistence (`tutor/database.py`, `tutor/models.py`)**: SQLite (`adaptive_tutor.db` by default) or PostgreSQL via SQLAlchemy storing users, documents, chunks, chat sessions, adaptive memory, topic learning states, and quiz history.

## Requirements & Installation

Prerequisites: **Python 3.11+** (verified on **Python 3.13.1**).

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env
```

Configure `.env` (or configure keys directly inside the app's **Settings** tab):
- Set `OPENROUTER_API_KEY` (default model `openai/gpt-4.1-mini`) **or** `GROQ_API_KEY` (default model `llama-3.1-8b-instant`). When both are set, OpenRouter is used unless `LLM_PROVIDER=groq`.
- Leave `DATABASE_URL=sqlite:///./adaptive_tutor.db` and `QDRANT_URL=local` for zero-infrastructure local execution.

## How to Run

### One-click launcher

- **Windows:** run `.\start.bat`
- **Linux / macOS:** run `./start.sh`

### Manual run

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501) in your browser.

## Project Structure

```text
├── app.py                   # Streamlit entry point, sidebar & navigation
├── ui/
│   ├── dashboard.py         # Quick actions, recent docs & chats
│   ├── chat.py              # Adaptive AI Tutor chat with LangGraph streaming & citations
│   ├── documents.py         # PDF/DOCX/TXT upload, indexing, and source page preview
│   ├── quiz.py              # Active Recall Quiz runner & history
│   ├── progress.py          # Accuracy trend, LearningState confidence & weak topics
│   ├── settings.py          # AI/RAG provider & .env settings
│   └── theme.py             # Styling & mode metadata
├── tutor/
│   ├── config.py            # Pydantic settings & .env updater
│   ├── database.py          # SQLAlchemy engine & additive migrations
│   ├── models.py            # ORM tables
│   ├── llm.py               # LangChain ChatOpenAI (OpenRouter) & ChatGroq factory
│   ├── embeddings.py        # LangChain HuggingFace/OpenAI embeddings & CrossEncoder reranker
│   ├── vector_store.py      # Shared QdrantClient & LangChain QdrantVectorStore
│   ├── ingestion.py         # PyMuPDF/DOCX/TXT parsing & RecursiveCharacterTextSplitter
│   ├── prompts.py           # Normal, Teacher (Formats A-E), Revision & Exam prompts
│   ├── topic_service.py     # Keyword-based academic topic detector
│   ├── learning_state.py    # Confidence decay, mistake tracking & mode suggestions
│   ├── evaluation.py        # LangChain structured answer grading
│   ├── sessions.py          # Chat session & adaptive memory persistence
│   ├── rag_graph.py         # LangGraph StateGraph for Adaptive RAG Tutor
│   ├── quiz_graph.py        # LangGraph StateGraph for Quiz generation & grading
│   └── analytics.py         # Progress metrics & recent activity
├── tests/                   # Pytest test suite
├── requirements.txt
├── .env.example
├── start.bat
└── start.sh
```

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
