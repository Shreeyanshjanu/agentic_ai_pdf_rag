"""Dashboard view showing quick actions, recent documents, and recent chats."""

from __future__ import annotations

import streamlit as st

from tutor.database import get_db
from tutor.models import Document
from tutor.sessions import list_chat_sessions


def render_dashboard(user_id: str, navigate_to) -> None:
    """Render the home dashboard."""
    st.markdown("# Adaptive AI Tutor")
    st.caption("Ready to master your study materials with adaptive RAG tutoring?")

    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("📤 Upload Material", type="primary", use_container_width=True):
            navigate_to("Documents")
    with c2:
        if st.button("💬 Start New Chat", use_container_width=True):
            st.session_state["active_session_id"] = None
            st.session_state["selected_doc_ids"] = []
            navigate_to("Chat")
    with c3:
        if st.button("🧠 Active Recall Quiz", use_container_width=True):
            navigate_to("Quizzes")

    st.divider()

    with get_db() as db:
        recent_docs = (
            db.query(Document)
            .filter(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
            .limit(5)
            .all()
        )
        recent_chats = list_chat_sessions(db, user_id)[:5]

    col_docs, col_chats = st.columns(2)

    with col_docs:
        h_left, h_right = st.columns([3, 1])
        h_left.subheader("Recent Documents")
        if h_right.button("View All", key="dash_all_docs", use_container_width=True):
            navigate_to("Documents")

        if not recent_docs:
            st.info("No documents uploaded yet. Upload PDF, DOCX, or TXT files to start.")
        else:
            for doc in recent_docs:
                size_kb = (doc.file_size or 0) / 1024
                size_str = f"{size_kb:.1f} KB" if size_kb < 1024 else f"{size_kb / 1024:.1f} MB"
                status_icon = "✅" if doc.status.value == "ready" else ("❌" if doc.status.value == "failed" else "⏳")
                row_l, row_r = st.columns([4, 1.3])
                with row_l:
                    st.markdown(f"**{doc.name}**")
                    st.caption(f"{status_icon} {doc.status.value.title()} • {doc.page_count or 0} pages • {size_str}")
                with row_r:
                    if doc.status.value == "ready":
                        if st.button("Chat", key=f"dash_doc_{doc.id}", use_container_width=True):
                            st.session_state["active_session_id"] = None
                            st.session_state["selected_doc_ids"] = [doc.id]
                            navigate_to("Chat")

    with col_chats:
        c_left, c_right = st.columns([3, 1])
        c_left.subheader("Recent Chats")
        if c_right.button("Open Chat", key="dash_all_chats", use_container_width=True):
            navigate_to("Chat")

        if not recent_chats:
            st.info("No recent chats yet. Start a conversation with your AI tutor!")
        else:
            for chat in recent_chats:
                row_l, row_r = st.columns([4, 1.3])
                with row_l:
                    pin_prefix = "📌 " if chat["is_pinned"] else ""
                    st.markdown(f"**{pin_prefix}{chat['title']}**")
                    st.caption(f"Mode: {chat['mode']} • {chat['time']}")
                with row_r:
                    if st.button("Resume", key=f"dash_chat_{chat['id']}", use_container_width=True):
                        st.session_state["active_session_id"] = chat["id"]
                        st.session_state["chat_mode"] = chat["mode"]
                        st.session_state["selected_doc_ids"] = chat["selected_doc_ids"]
                        navigate_to("Chat")

