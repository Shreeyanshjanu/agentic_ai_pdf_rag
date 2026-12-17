"""Adaptive AI Tutor Chat view powered by LangGraph streaming and Qdrant RAG."""

from __future__ import annotations

import streamlit as st

from tutor.config import get_settings
from tutor.database import get_db
from tutor.ingestion import DocumentIngestionError, list_user_documents, save_and_index_document
from tutor.rag_graph import stream_tutor_response
from tutor.sessions import (
    add_chat_message,
    create_chat_session,
    get_chat_session,
    get_session_adaptive_memory,
    get_session_messages,
    update_chat_session,
)
from ui.theme import MODE_META, SUGGESTED_PROMPTS


def _render_sources(sources: list[dict], msg_key: str, navigate_to) -> None:
    if not sources:
        return
    st.caption("Sources:")
    cols = st.columns(min(len(sources), 4))
    for idx, src in enumerate(sources):
        col = cols[idx % len(cols)]
        label = f"Pg {src.get('page', '?')} • {src.get('docName', 'Document')}"
        if col.button(label, key=f"src_{msg_key}_{idx}", use_container_width=True):
            st.session_state["highlight_doc_id"] = src.get("docId")
            st.session_state["highlight_page"] = src.get("page")
            navigate_to("Documents")


def render_chat(user_id: str, navigate_to) -> None:
    """Render adaptive tutor chat with 4 modes, RAG citations, and LangGraph streaming."""
    cfg = get_settings()
    session_id = st.session_state.get("active_session_id")

    with get_db() as db:
        ready_docs = [d for d in list_user_documents(db, user_id) if d["status"] == "ready"]
        doc_name_by_id = {d["id"]: d["name"] for d in ready_docs}

        session_obj = get_chat_session(db, user_id, session_id) if session_id else None
        if session_id and not session_obj:
            session_id = None
            st.session_state["active_session_id"] = None

        exam_history, session_topics, persisted_doc_ids = get_session_adaptive_memory(session_obj)
        messages = get_session_messages(db, user_id, session_id) if session_id else []

    if "chat_mode" not in st.session_state:
        st.session_state["chat_mode"] = session_obj.mode if session_obj and session_obj.mode else "NORMAL"
    if "selected_doc_ids" not in st.session_state:
        st.session_state["selected_doc_ids"] = [d for d in persisted_doc_ids if d in doc_name_by_id]

    valid_selected = [d for d in (st.session_state.get("selected_doc_ids") or []) if d in doc_name_by_id]
    if valid_selected != st.session_state.get("selected_doc_ids"):
        st.session_state["selected_doc_ids"] = valid_selected

    current_mode = st.session_state["chat_mode"]
    mode_info = MODE_META.get(current_mode, MODE_META["NORMAL"])

    h_left, h_mid, h_right = st.columns([2.6, 1.4, 1.2])
    with h_left:
        st.markdown(
            f"### 🧠 AI Tutor &nbsp; "
            f"<span class='tutor-pill' style='color:{mode_info['color']};background:{mode_info['bg']};'>"
            f"{mode_info['label']} • {mode_info['subtitle']}</span>",
            unsafe_allow_html=True,
        )
    with h_mid:
        modes = ["NORMAL", "TEACHER", "REVISION", "EXAM"]
        chosen_mode = st.selectbox(
            "Tutor Mode",
            options=modes,
            index=modes.index(current_mode) if current_mode in modes else 0,
            format_func=lambda m: MODE_META[m]["label"],
            label_visibility="collapsed",
        )
        if chosen_mode != current_mode:
            st.session_state["chat_mode"] = chosen_mode
            if session_id:
                with get_db() as db:
                    update_chat_session(db, user_id, session_id, mode=chosen_mode)
            st.rerun()
    with h_right:
        active_topic = st.session_state.get("last_topic") or (session_obj.topic if session_obj else None)
        if active_topic:
            st.markdown(
                f"<div style='text-align:right;padding-top:6px;'>"
                f"<span class='tutor-pill' style='color:#10b981;background:rgba(16,185,129,0.12);'>"
                f"Topic: {active_topic.replace('_', ' ').title()}</span></div>",
                unsafe_allow_html=True,
            )

    if not cfg.active_llm_provider():
        st.warning("No LLM API key configured. Add `OPENROUTER_API_KEY` or `GROQ_API_KEY` in Settings or `.env` to chat.")

    last_conf = st.session_state.get("last_confidence_score")
    suggest_mode = st.session_state.get("last_suggested_mode")
    if suggest_mode or last_conf is not None:
        b_left, b_right = st.columns([4, 1.3])
        parts: list[str] = []
        if last_conf is not None:
            parts.append(f"**Proficiency:** {last_conf * 100:.0f}%")
        if suggest_mode:
            parts.append(f"**System Suggests:** `{suggest_mode}` mode")
        b_left.info("  |  ".join(parts))
        if suggest_mode and suggest_mode != current_mode:
            if b_right.button(f"Switch to {suggest_mode.title()}", type="primary", use_container_width=True):
                st.session_state["chat_mode"] = suggest_mode
                st.session_state["last_suggested_mode"] = None
                if session_id:
                    with get_db() as db:
                        update_chat_session(db, user_id, session_id, mode=suggest_mode)
                st.rerun()

    ctx_col, attach_col = st.columns([4.2, 1.2])
    with ctx_col:
        chosen_docs = st.multiselect(
            "Context Documents",
            options=[d["id"] for d in ready_docs],
            default=valid_selected,
            format_func=lambda doc_id: doc_name_by_id.get(doc_id, doc_id),
            placeholder="Select indexed documents (optional in Normal mode; uses all ready docs in Tutor modes if empty)",
            label_visibility="collapsed",
        )
        if chosen_docs != valid_selected:
            st.session_state["selected_doc_ids"] = chosen_docs
            if session_id:
                with get_db() as db:
                    update_chat_session(db, user_id, session_id, selected_doc_ids=chosen_docs)

    with attach_col:
        with st.popover("📎 Attach file", use_container_width=True):
            with st.form("quick_chat_upload", clear_on_submit=True):
                quick_file = st.file_uploader(
                    "Upload PDF, DOCX, or TXT",
                    type=["pdf", "docx", "txt"],
                    label_visibility="collapsed",
                )
                attach_submit = st.form_submit_button("Index & Attach", type="primary", use_container_width=True)
            if attach_submit and quick_file is not None:
                with st.spinner(f"Indexing {quick_file.name}..."):
                    try:
                        with get_db() as db:
                            new_doc = save_and_index_document(
                                db, user_id, quick_file.name, quick_file.getvalue()
                            )
                        updated_ids = list(dict.fromkeys([*chosen_docs, new_doc.id]))
                        st.session_state["selected_doc_ids"] = updated_ids
                        if session_id:
                            with get_db() as db:
                                update_chat_session(db, user_id, session_id, selected_doc_ids=updated_ids)
                        st.success(f"Attached {new_doc.name}")
                        st.rerun()
                    except DocumentIngestionError as err:
                        st.error(str(err))
                    except Exception as err:
                        st.error(f"Could not index file: {err}")

    if not messages:
        st.info("Ask anything about your study materials. I will retrieve relevant pages and cite sources!")
    else:
        for msg in messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg["role"] == "assistant" and msg.get("sources"):
                    _render_sources(msg["sources"], msg["id"], navigate_to)

    queued_prompt: str | None = st.session_state.pop("queued_prompt", None)
    if st.session_state.get("last_finish_reason") == "length" and messages:
        if st.button("Continue reply", key="continue_truncated_reply"):
            queued_prompt = "Continue from where your previous reply stopped. Do not repeat the parts you already covered."

    chips = SUGGESTED_PROMPTS.get(current_mode, SUGGESTED_PROMPTS["NORMAL"])
    chip_cols = st.columns(len(chips))
    for idx, (label, prompt_text) in enumerate(chips):
        if chip_cols[idx].button(f"✨ {label}", key=f"chip_{current_mode}_{idx}", use_container_width=True):
            queued_prompt = prompt_text

    typed_prompt = st.chat_input("Ask a question about your documents...")
    user_query = typed_prompt or queued_prompt
    if not user_query:
        return

    if not session_id:
        with get_db() as db:
            created = create_chat_session(
                db,
                user_id=user_id,
                title=user_query,
                mode=current_mode,
                selected_doc_ids=st.session_state.get("selected_doc_ids") or [],
            )
            session_id = created.id
        st.session_state["active_session_id"] = session_id

    history_for_graph = [
        {"role": m["role"], "content": m["content"]}
        for m in messages[-5:]
    ]

    with st.chat_message("user"):
        st.markdown(user_query)

    with st.chat_message("assistant"):
        token_stream, result_meta = stream_tutor_response(
            {
                "user_id": user_id,
                "session_id": session_id,
                "query": user_query,
                "mode": current_mode,
                "selected_doc_ids": st.session_state.get("selected_doc_ids") or [],
                "conversation_history": history_for_graph,
                "exam_history": exam_history,
                "session_topics": session_topics,
            }
        )
        streamed_text = st.write_stream(token_stream)
        final_answer = result_meta.get("answer") or (streamed_text if isinstance(streamed_text, str) else "")

    if final_answer:
        with get_db() as db:
            add_chat_message(db, session_id, "user", user_query)
            add_chat_message(db, session_id, "assistant", final_answer, sources=result_meta.get("sources"))
            update_chat_session(
                db,
                user_id,
                session_id,
                mode=current_mode,
                topic=result_meta.get("detected_topic"),
                selected_doc_ids=st.session_state.get("selected_doc_ids") or [],
                exam_history=result_meta.get("exam_history"),
                session_topics=result_meta.get("session_topics"),
            )

    if result_meta.get("detected_topic"):
        st.session_state["last_topic"] = result_meta["detected_topic"]
    st.session_state["last_suggested_mode"] = result_meta.get("suggested_mode")
    if result_meta.get("confidence_score") is not None:
        st.session_state["last_confidence_score"] = result_meta["confidence_score"]
    st.session_state["last_finish_reason"] = result_meta.get("finish_reason", "stop")

    st.rerun()
