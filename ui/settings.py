"""Settings page for LangChain, LLM provider, and RAG pipeline configuration."""

from __future__ import annotations

import streamlit as st

from tutor.config import get_settings, update_env_file


def render_settings() -> None:
    """Render AI and RAG configuration settings."""
    st.markdown("# ⚙️ Settings")
    st.caption("Configure your LLM provider, API keys, embeddings, and RAG pipeline.")

    cfg = get_settings()
    active = cfg.active_llm_provider()
    if active:
        st.success(f"Active LLM provider: **{active.upper()}**")
    else:
        st.warning("No API key set yet. Add an OpenRouter or Groq key below to enable chat and quizzes.")

    if cfg.OPENROUTER_API_KEY.strip() and not cfg.OPENROUTER_API_KEY.strip().startswith("sk-or-"):
        st.error("`OPENROUTER_API_KEY` does not start with `sk-or-`. Fix the key or switch LLM Provider to `groq`.")

    with st.form("ai_rag_settings_form"):
        st.subheader("LLM Providers")
        provider_options = ["auto", "openrouter", "groq"]
        llm_provider = st.selectbox(
            "LLM Provider",
            options=provider_options,
            index=provider_options.index(cfg.LLM_PROVIDER) if cfg.LLM_PROVIDER in provider_options else 0,
            help="auto uses OpenRouter when OPENROUTER_API_KEY is set, otherwise Groq.",
        )
        openrouter_key = st.text_input("OpenRouter API Key", value=cfg.OPENROUTER_API_KEY, type="password")
        openrouter_model = st.text_input("OpenRouter Model", value=cfg.OPENROUTER_MODEL)
        groq_key = st.text_input("Groq API Key (fallback)", value=cfg.GROQ_API_KEY, type="password")
        groq_model = st.text_input("Groq Model", value=cfg.GROQ_MODEL)

        st.subheader("RAG & Retrieval Pipeline")
        col1, col2 = st.columns(2)
        with col1:
            embedding_provider = st.selectbox(
                "Embedding Provider",
                options=["local", "openrouter"],
                index=0 if cfg.EMBEDDING_PROVIDER == "local" else 1,
                help="Local uses sentence-transformers MiniLM; openrouter uses openai/text-embedding-3-small.",
            )
            vector_top_k = st.number_input("Vector Search Top-K", min_value=1, max_value=30, value=cfg.VECTOR_SEARCH_TOP_K)
            chunk_size = st.number_input("Chunk Size (chars)", min_value=128, max_value=2048, value=cfg.CHUNK_SIZE)
            enable_reranking = st.checkbox("Enable Cross-Encoder Reranking", value=cfg.ENABLE_RERANKING)
        with col2:
            max_output_tokens = st.number_input("Max Output Tokens", min_value=256, max_value=16384, value=cfg.CHAT_MAX_OUTPUT_TOKENS)
            rerank_top_k = st.number_input("Rerank Top-K", min_value=1, max_value=15, value=cfg.RERANK_TOP_K)
            chunk_overlap = st.number_input("Chunk Overlap (chars)", min_value=0, max_value=500, value=cfg.CHUNK_OVERLAP)
            enable_query_rewrite = st.checkbox("Enable LLM Query Rewriting", value=cfg.ENABLE_QUERY_REWRITE)

        save_ai = st.form_submit_button("Save AI & RAG Settings", type="primary")

    if save_ai:
        update_env_file(
            {
                "LLM_PROVIDER": llm_provider,
                "OPENROUTER_API_KEY": openrouter_key.strip(),
                "OPENROUTER_MODEL": openrouter_model.strip() or "openai/gpt-4.1-mini",
                "GROQ_API_KEY": groq_key.strip(),
                "GROQ_MODEL": groq_model.strip() or "llama-3.1-8b-instant",
                "EMBEDDING_PROVIDER": embedding_provider,
                "VECTOR_SEARCH_TOP_K": str(int(vector_top_k)),
                "RERANK_TOP_K": str(int(rerank_top_k)),
                "CHUNK_SIZE": str(int(chunk_size)),
                "CHUNK_OVERLAP": str(int(chunk_overlap)),
                "CHAT_MAX_OUTPUT_TOKENS": str(int(max_output_tokens)),
                "ENABLE_RERANKING": "true" if enable_reranking else "false",
                "ENABLE_QUERY_REWRITE": "true" if enable_query_rewrite else "false",
            }
        )
        st.success("Configuration saved to .env and reloaded.")

