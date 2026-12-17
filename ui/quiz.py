"""Active Recall Quiz Generator, interactive test runner, and history view."""

from __future__ import annotations

import streamlit as st

from tutor.config import get_settings
from tutor.database import get_db
from tutor.ingestion import list_user_documents
from tutor.quiz_graph import generate_quiz_for_user, list_quiz_history, submit_quiz_answers


def render_quiz(user_id: str) -> None:
    """Render quiz setup, interactive active-recall quiz runner, and quiz history."""
    cfg = get_settings()
    st.markdown("# 🧠 Active Recall Quizzes")
    st.caption("Generate LangGraph-powered multiple-choice quizzes directly from your indexed documents.")

    with get_db() as db:
        ready_docs = [d for d in list_user_documents(db, user_id) if d["status"] == "ready"]
        history = list_quiz_history(db, user_id)

    doc_name_map = {d["id"]: d["name"] for d in ready_docs}

    if not cfg.active_llm_provider():
        st.warning("No LLM API key configured. Add `OPENROUTER_API_KEY` or `GROQ_API_KEY` in Settings or `.env`.")

    active_quiz = st.session_state.get("active_quiz")
    quiz_result = st.session_state.get("quiz_result")

    with st.expander("Generate a New Quiz", expanded=(active_quiz is None and quiz_result is None)):
        if not ready_docs:
            st.info("Upload and index at least one document in **Documents** before generating a quiz.")
        else:
            selected_docs = st.multiselect(
                "Documents to include (leave empty for all ready documents)",
                options=[d["id"] for d in ready_docs],
                format_func=lambda doc_id: doc_name_map.get(doc_id, doc_id),
                key="quiz_doc_select",
            )
            num_q = st.slider("Number of questions", min_value=3, max_value=10, value=5, key="quiz_num_q")
            if st.button("Generate Quiz", type="primary"):
                with st.spinner("LangGraph is sampling study chunks and crafting questions..."):
                    try:
                        generated = generate_quiz_for_user(
                            user_id=user_id,
                            document_ids=selected_docs,
                            num_questions=num_q,
                        )
                        st.session_state["active_quiz"] = generated
                        st.session_state["quiz_idx"] = 0
                        st.session_state["quiz_answers"] = []
                        st.session_state["quiz_answered"] = False
                        st.session_state["quiz_selected_opt"] = None
                        st.session_state["quiz_result"] = None
                        st.rerun()
                    except Exception as err:
                        st.error(f"Could not generate quiz: {err}")

    if quiz_result:
        with st.container(border=True):
            st.markdown("## 🎉 Quiz Complete!")
            st.metric(
                "Your Score",
                f"{quiz_result['correctCount']} / {quiz_result['totalQuestions']}",
                f"{round(quiz_result['accuracy'])}% accuracy",
            )
            if st.button("Start Another Quiz", type="primary"):
                st.session_state["quiz_result"] = None
                st.session_state["active_quiz"] = None
                st.rerun()

    elif active_quiz and active_quiz.get("questions"):
        questions = active_quiz["questions"]
        idx = int(st.session_state.get("quiz_idx", 0))
        q = questions[idx]
        answered = bool(st.session_state.get("quiz_answered", False))

        with st.container(border=True):
            st.subheader(active_quiz.get("title", "Study Quiz"))
            st.caption(f"Question {idx + 1} of {len(questions)}")
            st.progress((idx + 1) / len(questions))

            st.markdown(f"### {q['question']}")
            options = q["options"]

            choice = st.radio(
                "Choose one answer:",
                options=list(range(len(options))),
                format_func=lambda i: options[i],
                disabled=answered,
                key=f"quiz_radio_{active_quiz['quizId']}_{idx}",
            )

            if not answered:
                if st.button("Check Answer", type="primary"):
                    st.session_state["quiz_selected_opt"] = choice
                    st.session_state["quiz_answered"] = True
                    st.session_state["quiz_answers"].append(int(choice))
                    st.rerun()
            else:
                selected_opt = st.session_state.get("quiz_selected_opt")
                correct_idx = q["correctAnswer"]
                if selected_opt == correct_idx:
                    st.success(f"Correct! **{options[correct_idx]}**")
                else:
                    st.error(f"Incorrect. Correct answer: **{options[correct_idx]}**")

                if q.get("explanation"):
                    st.info(f"**Explanation:** {q['explanation']}")

                btn_label = "Next Question →" if idx < len(questions) - 1 else "Finish & Grade Quiz"
                if st.button(btn_label, type="primary"):
                    if idx < len(questions) - 1:
                        st.session_state["quiz_idx"] = idx + 1
                        st.session_state["quiz_answered"] = False
                        st.session_state["quiz_selected_opt"] = None
                        st.rerun()
                    else:
                        with get_db() as db:
                            res = submit_quiz_answers(
                                db,
                                user_id=user_id,
                                quiz_id=active_quiz["quizId"],
                                answers=st.session_state["quiz_answers"],
                            )
                        st.session_state["quiz_result"] = res
                        st.session_state["active_quiz"] = None
                        st.rerun()

    st.divider()
    st.subheader("Past Quiz History")
    if not history:
        st.caption("No completed quizzes yet.")
    else:
        for item in history[:10]:
            st.markdown(
                f"- **{item['title']}** — **{item['accuracy']}%** "
                f"({item['correctCount']}/{item['totalQuestions']}) • _{item['completedAt']}_"
            )
