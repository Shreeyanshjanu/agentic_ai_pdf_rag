"""Main Streamlit entry point for the Adaptive AI Tutor."""

from __future__ import annotations

import streamlit as st

from tutor.database import get_db, get_or_create_default_user, init_db
from tutor.sessions import delete_chat_session, list_chat_sessions, update_chat_session
from tutor.vector_store import vector_store
from ui.chat import render_chat
from ui.dashboard import render_dashboard
from ui.documents import render_documents
from ui.progress import render_progress
from ui.quiz import render_quiz
from ui.settings import render_settings
from ui.theme import inject_global_styles

NAV_PAGES = [
    ("Dashboard", "🏠"),
    ("Chat", "💬"),
    ("Documents", "📚"),
    ("Quizzes", "🧠"),
    ("Progress", "📊"),
    ("Settings", "⚙️"),
]


@st.cache_resource
def _startup_services() -> bool:
    """Initialize relational DB tables and shared vector store once per server lifecycle."""
    init_db()
    with vector_store():
        pass
    return True


def _navigate_to(page: str) -> None:
    st.session_state["current_page"] = page
    st.rerun()


def _render_sidebar_session_item(user_id: str, session_item: dict) -> None:
    sid = session_item["id"]
    is_active = st.session_state.get("active_session_id") == sid and st.session_state.get("current_page") == "Chat"
    label = f"{'▶ ' if is_active else ''}{session_item['title']}"

    col_open, col_menu = st.columns([4.2, 1])
    if col_open.button(label, key=f"open_sess_{sid}", use_container_width=True):
        st.session_state["active_session_id"] = sid
        st.session_state["chat_mode"] = session_item["mode"]
        st.session_state["selected_doc_ids"] = session_item["selected_doc_ids"]
        st.session_state["last_topic"] = session_item.get("topic")
        st.session_state["last_suggested_mode"] = None
        st.session_state["last_confidence_score"] = None
        st.session_state["last_finish_reason"] = "stop"
        _navigate_to("Chat")

    with col_menu.popover("⋯", use_container_width=True):
        pin_label = "Unpin" if session_item["is_pinned"] else "Pin"
        if st.button(f"📌 {pin_label}", key=f"pin_{sid}", use_container_width=True):
            with get_db() as db:
                update_chat_session(db, user_id, sid, is_pinned=not session_item["is_pinned"])
            st.rerun()

        with st.form(f"rename_form_{sid}", clear_on_submit=False):
            new_title = st.text_input("Rename", value=session_item["title"], label_visibility="collapsed")
            if st.form_submit_button("Save Name", use_container_width=True):
                with get_db() as db:
                    update_chat_session(db, user_id, sid, title=new_title)
                st.rerun()

        if st.button("🗑️ Delete", key=f"del_sess_{sid}", use_container_width=True):
            with get_db() as db:
                delete_chat_session(db, user_id, sid)
            if st.session_state.get("active_session_id") == sid:
                st.session_state["active_session_id"] = None
            st.rerun()


def main() -> None:
    st.set_page_config(
        page_title="Adaptive AI Tutor",
        page_icon="🧠",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    _startup_services()
    inject_global_styles()

    with get_db() as db:
        default_user = get_or_create_default_user(db)
        user_id = default_user.id

    current_page = st.session_state.get("current_page", "Dashboard")

    with st.sidebar:
        st.markdown("## 🧠 Study Assistant")
        st.caption("Adaptive RAG • LangChain • LangGraph")

        if st.button("➕ New Chat", type="primary", use_container_width=True):
            st.session_state["active_session_id"] = None
            st.session_state["last_topic"] = None
            st.session_state["last_suggested_mode"] = None
            st.session_state["last_confidence_score"] = None
            st.session_state["last_finish_reason"] = "stop"
            _navigate_to("Chat")

        st.markdown("### Navigation")
        for page_name, icon in NAV_PAGES:
            prefix = "● " if current_page == page_name else ""
            if st.button(f"{prefix}{icon} {page_name}", key=f"nav_{page_name}", type="secondary", use_container_width=True):
                _navigate_to(page_name)

        st.divider()
        with get_db() as db:
            sessions = list_chat_sessions(db, user_id)

        pinned = [s for s in sessions if s["is_pinned"]]
        recent = [s for s in sessions if not s["is_pinned"]]

        if pinned:
            st.caption("PINNED CHATS")
            for item in pinned:
                _render_sidebar_session_item(user_id, item)

        st.caption("RECENT CHATS")
        if not recent and not pinned:
            st.caption("_No chat history yet_")
        else:
            for item in recent[:15]:
                _render_sidebar_session_item(user_id, item)

    if current_page == "Dashboard":
        render_dashboard(user_id, _navigate_to)
    elif current_page == "Chat":
        render_chat(user_id, _navigate_to)
    elif current_page == "Documents":
        render_documents(user_id, _navigate_to)
    elif current_page == "Quizzes":
        render_quiz(user_id)
    elif current_page == "Progress":
        render_progress(user_id, _navigate_to)
    elif current_page == "Settings":
        render_settings()
    else:
        render_dashboard(user_id, _navigate_to)


if __name__ == "__main__":
    main()
