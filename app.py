"""Run with: streamlit run app.py"""

import os
from pathlib import Path
from time import monotonic

import streamlit as st

from agent import Citation, Turn, ask
from document import MAX_MB, MAX_PAGES, DocumentError, PdfIndex, preview
from provider import ConfigurationError, get_model

ASSETS = Path(__file__).parent / "assets"
st.set_page_config(
    page_title="Folio | PDF chat", page_icon=":material/auto_stories:", layout="wide"
)
state = st.session_state
state.setdefault("pdf", None)
state.setdefault("turns", [])
state.setdefault("requests", [])
state.setdefault("draft", "")
state.setdefault("pending", "")
state.setdefault("error", "")


def open_pdf(name: str, data: bytes, question: str = ""):
    try:
        with st.spinner("Reading your PDF..."):
            document = PdfIndex.build(name, data)
    except DocumentError as error:
        st.error(str(error))
        return
    state.update(pdf=document, turns=[], pending=question, error="")
    st.rerun()


@st.dialog("Attach a PDF")
def upload():
    st.caption(f"One text-based PDF, up to {MAX_MB} MB and {MAX_PAGES} pages.")
    file = st.file_uploader("Choose a PDF", type="pdf", label_visibility="collapsed")
    if file:
        open_pdf(file.name, file.getvalue(), state.draft)


@st.dialog("How Folio works")
def help_dialog():
    st.markdown(
        "1. Attach a PDF with selectable text. Scans need OCR first.\n"
        "2. Ask a question. Folio searches the text and can try a different search once.\n"
        "3. Open a page reference to check the quote against the original."
    )
    st.caption(
        "Your file and chat stay in this server session. When you ask a question, "
        "the model provider receives your question, recent chat context and relevant "
        "excerpts. Short documents may fit entirely in these excerpts. "
        "Avoid uploading sensitive information."
    )


@st.dialog("PDF preview", width="large")
def show_page(document: PdfIndex, source: Citation | None = None):
    if source:
        st.caption(f"Source on page {source.page}")
        st.text(source.quote)
        number = source.page
    else:
        number = st.number_input("Page", 1, document.page_count, 1, step=1)
    try:
        st.image(
            preview(document.data, number), width="stretch", alt=f"PDF page {number}"
        )
    except Exception:  # noqa: BLE001 - malformed pages must not break the chat
        st.warning("This page could not be rendered. Check your original PDF.")


def header():
    with st.container(
        horizontal=True, vertical_alignment="center", wrap=False, gap="xsmall"
    ):
        st.header(
            ":orange[:material/auto_stories:] Folio", anchor=False, width="content"
        )
        st.space("stretch")
        if state.pdf and st.button("New chat", icon=":material/add:", type="tertiary"):
            state.update(pdf=None, turns=[], draft="", pending="", error="")
            st.rerun()
        if st.button(
            "How it works" if not state.pdf else "",
            icon=":material/help_outline:",
            type="tertiary",
            help="How it works" if state.pdf else None,
        ):
            help_dialog()


def welcome():
    st.space(68)
    st.image(str(ASSETS / "folder.webp"), width=144, alt="Folder of PDF pages")
    st.title("Chat with your :orange[PDF]", anchor=False, text_alignment="center")
    st.markdown(
        "Ask questions, get a summary, and check the original pages.",
        text_alignment="center",
    )
    st.space("xsmall")
    if state.draft:
        state.first_question = state.draft
        state.draft = ""
    prompt = st.chat_input(
        "Attach a PDF and ask anything...",
        key="first_question",
        accept_file=True,
        file_type="pdf",
        max_upload_size=MAX_MB,
        height=88,
        max_chars=2000,
    )
    if prompt:
        question = prompt.text.strip()
        if prompt.files:
            file = prompt.files[0]
            open_pdf(file.name, file.getvalue(), question)
        else:
            state.draft = question
            upload()
    with st.container(horizontal=True, horizontal_alignment="center", gap="small"):
        if st.button("Upload PDF", type="primary", icon=":material/upload_file:"):
            upload()
        if st.button("Try a sample", icon=":material/description:"):
            sample = ASSETS / "Hackathon-guide.pdf"
            open_pdf(sample.name, sample.read_bytes())
    st.space(4)
    st.caption(
        ":material/lock_outline: Session only   ·   Text-based PDFs up to 20 MB",
        text_alignment="center",
    )


def display_turn(document: PdfIndex, turn: Turn, index: int):
    with st.chat_message("user", avatar=":material/person:"):
        st.text(turn.question)
    with st.chat_message("assistant", avatar=":material/auto_stories:"):
        # Use plain text for model output and quotes. No untrusted links or images.
        st.text(turn.answer)
        if turn.sources:
            with st.container(
                horizontal=True, gap="xsmall", vertical_alignment="center"
            ):
                st.caption("Sources", width="content")
                for i, source in enumerate(turn.sources):
                    if st.button(
                        f"Page {source.page}",
                        key=f"ref-{index}-{i}",
                        icon=":material/find_in_page:",
                    ):
                        show_page(document, source)
        if turn.retried:
            st.caption("Searched twice")


def answer(document: PdfIndex):
    now = monotonic()
    state.requests = [t for t in state.requests if now - t < 60]
    try:
        model = get_model()
        if len(state.requests) >= int(os.getenv("QUESTIONS_PER_MINUTE", "10")):
            state.error = "Please wait a minute before asking another question."
            return
        state.requests.append(now)
        with st.spinner("Checking the PDF..."):
            turn = ask(document, state.pending, state.turns, model)
        state.turns.append(turn)
        state.pending = ""
    except ConfigurationError as error:
        state.error = str(error)
    except Exception:  # noqa: BLE001 - never display raw provider errors
        # Provider exceptions may include request details. Don't render them.
        state.error = (
            "I couldn't get a valid reply. Retry or check the model settings and quota."
        )


def chat(document: PdfIndex):
    with st.container(
        border=True, horizontal=True, vertical_alignment="center", wrap=False
    ):
        with st.container(gap=None):
            st.text(document.name)
            st.caption(
                f"{document.page_count} page{'s' if document.page_count != 1 else ''} · Ready"
            )
        if st.button("Preview", icon=":material/visibility:"):
            show_page(document)
    if not state.turns and not state.pending:
        st.space("large")
        st.header("What would you like to know?", anchor=False, text_alignment="center")
        with st.container(horizontal=True, horizontal_alignment="center"):
            for label, icon, query in [
                ("Summarize", "short_text", "Summarize this PDF in a short paragraph."),
                (
                    "Key points",
                    "format_list_bulleted",
                    "List the key points of this document.",
                ),
                ("Important dates", "event", "Which dates are important and why?"),
            ]:
                if st.button(label, icon=f":material/{icon}:"):
                    state.pending = query
                    st.rerun()
    for i, turn in enumerate(state.turns):
        display_turn(document, turn, i)
    with (
        st.bottom,
        st.container(horizontal_alignment="center"),
        st.container(width=760),
    ):
        prompt = st.chat_input(
            "Ask a question about this PDF...",
            max_chars=2000,
            disabled=bool(state.pending and not state.error),
        )
        st.caption(
            "AI can make mistakes. Check the cited pages.",
            text_alignment="center",
        )
    if prompt and prompt.strip():
        state.pending, state.error = prompt.strip(), ""
        st.rerun()
    if state.pending:
        with st.chat_message("user", avatar=":material/person:"):
            st.text(state.pending)
        if not state.error:
            answer(document)
            st.rerun()
        st.warning(state.error)
        if st.button("Retry", icon=":material/refresh:"):
            state.error = ""
            st.rerun()


header()
with st.container(horizontal_alignment="center"):
    if state.pdf is None:
        with st.container(width=720, horizontal_alignment="center"):
            welcome()
    else:
        # Clear the upload form before a potentially slow first model call.
        st.empty()
        with st.container(width=760):
            chat(state.pdf)
