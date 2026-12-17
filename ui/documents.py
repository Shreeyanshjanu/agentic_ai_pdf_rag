"""Document upload, management, and cited-page preview view."""

from __future__ import annotations

import streamlit as st

from tutor.config import get_settings
from tutor.database import get_db
from tutor.ingestion import (
    DocumentIngestionError,
    delete_user_document,
    get_document_page_excerpts,
    list_user_documents,
    save_and_index_document,
)


def render_documents(user_id: str, navigate_to) -> None:
    """Render document uploader, citation preview, and indexed document list."""
    cfg = get_settings()
    st.markdown("# 📚 Documents")
    st.caption(
        f"Upload PDF, DOCX, or TXT study materials (up to {cfg.MAX_FILE_SIZE_MB} MB). "
        f"Embedding provider: **{cfg.EMBEDDING_PROVIDER}**."
    )

    highlight_doc_id = st.session_state.get("highlight_doc_id")
    highlight_page = st.session_state.get("highlight_page")
    if highlight_doc_id and highlight_page:
        with get_db() as db:
            preview = get_document_page_excerpts(db, user_id, highlight_doc_id, int(highlight_page))
        if preview:
            with st.container(border=True):
                h_col, c_col = st.columns([5, 1])
                h_col.markdown(f"### 📌 Source Reference: **{preview['doc_name']}** — Page {preview['page']}")
                if c_col.button("Close", key="close_source_preview", use_container_width=True):
                    st.session_state["highlight_doc_id"] = None
                    st.session_state["highlight_page"] = None
                    st.rerun()
                st.text_area(
                    "Indexed page content",
                    value=preview["content"],
                    height=220,
                    disabled=True,
                    label_visibility="collapsed",
                )

    with st.form("upload_document_form", clear_on_submit=True):
        uploaded_file = st.file_uploader(
            "Choose a PDF, DOCX, or TXT file",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=False,
        )
        submit_upload = st.form_submit_button("Upload & Index Document", type="primary")

    if submit_upload:
        if uploaded_file is None:
            st.warning("Select a file first before clicking Upload & Index.")
        else:
            with st.spinner(f"Parsing, chunking, and vector-indexing '{uploaded_file.name}'..."):
                try:
                    with get_db() as db:
                        doc = save_and_index_document(
                            db,
                            user_id=user_id,
                            filename=uploaded_file.name,
                            file_bytes=uploaded_file.getvalue(),
                        )
                    st.success(f"Indexed **{doc.name}** ({doc.page_count} pages) and ready for RAG chat.")
                except DocumentIngestionError as err:
                    st.error(str(err))
                except Exception as err:
                    st.error(f"Indexing failed: {err}")

    st.divider()
    with get_db() as db:
        docs = list_user_documents(db, user_id)

    st.subheader(f"Your Files ({len(docs)})")
    if not docs:
        st.info("No documents uploaded yet.")
        return

    for doc in docs:
        is_highlighted = highlight_doc_id == doc["id"]
        with st.container(border=True):
            info_col, status_col, action_col = st.columns([4, 1.5, 2])
            with info_col:
                icon = "📕" if doc["type"] == "pdf" else ("📘" if doc["type"] == "docx" else "📄")
                prefix = "🔎 " if is_highlighted else ""
                st.markdown(f"**{prefix}{icon} {doc['name']}**")
                st.caption(
                    f"{doc['size']} • {doc['pages']} pages • {doc['date_added']} • "
                    f"Embeddings: `{doc['embedding_provider']}`"
                )
            with status_col:
                if doc["status"] == "ready":
                    st.success("Ready")
                elif doc["status"] == "failed":
                    st.error("Failed")
                else:
                    st.warning("Processing")
            with action_col:
                b1, b2 = st.columns(2)
                if doc["status"] == "ready":
                    if b1.button("Chat", key=f"doc_chat_{doc['id']}", use_container_width=True):
                        st.session_state["active_session_id"] = None
                        st.session_state["selected_doc_ids"] = [doc["id"]]
                        navigate_to("Chat")
                if b2.button(
                    "Delete",
                    key=f"doc_del_{doc['id']}",
                    disabled=doc["status"] in {"pending", "processing"},
                    use_container_width=True,
                ):
                    with get_db() as db:
                        delete_user_document(db, user_id, doc["id"])
                    if highlight_doc_id == doc["id"]:
                        st.session_state["highlight_doc_id"] = None
                        st.session_state["highlight_page"] = None
                    selected = st.session_state.get("selected_doc_ids") or []
                    if doc["id"] in selected:
                        st.session_state["selected_doc_ids"] = [d for d in selected if d != doc["id"]]
                    st.rerun()

