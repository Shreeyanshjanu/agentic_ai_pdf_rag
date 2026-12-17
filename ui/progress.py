"""Performance analytics, topic confidence tracking, and recent activity view."""

from __future__ import annotations

import streamlit as st

from tutor.analytics import get_progress_summary, get_recent_activity
from tutor.database import get_db


def render_progress(user_id: str, navigate_to) -> None:
    """Render quiz accuracy trends, adaptive LearningState topic mastery, and recent activity."""
    st.markdown("# 📊 Performance Analytics")
    st.caption("Track your quiz mastery, topic confidence scores, and weak areas across study materials.")

    with get_db() as db:
        summary = get_progress_summary(db, user_id)
        activity = get_recent_activity(db, user_id)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Overall Accuracy", summary["overall_accuracy"])
    m2.metric("Quizzes Completed", summary["quizzes_completed"])
    m3.metric("Concepts Mastered", summary["concepts_mastered"])
    m4.metric("Tracked Topics", len(summary["topic_states"]))

    st.divider()

    chart_col, focus_col = st.columns([1.6, 1])

    with chart_col:
        st.subheader("Accuracy Trend (Last 7 Quizzes)")
        trend = summary["accuracy_trend"]
        chart_data = {f"Q{idx + 1}": val for idx, val in enumerate(trend)}
        st.bar_chart(chart_data)

        st.subheader("Topic Confidence Scores")
        topic_states = summary["topic_states"]
        if not topic_states:
            st.info("No topic confidence scores tracked yet. Practice in Teacher or Exam chat mode to build your proficiency profile.")
        else:
            for item in topic_states:
                conf = item["confidence"]
                badge = "🔴 Needs Revision" if conf < 40 else ("🟢 Exam Ready" if conf > 70 else "🟡 Learning")
                st.markdown(f"**{item['topic'].replace('_', ' ').title()}** — {conf:.0f}% ({badge} • Mistakes: {item['mistakes']})")
                st.progress(min(1.0, max(0.0, conf / 100.0)))

    with focus_col:
        st.subheader("Focus Areas")
        st.caption("Quizzes below 80% accuracy needing review.")
        weak_topics = summary["weak_topics"]
        if not weak_topics:
            st.success("No weak quiz topics identified yet. Great work!")
        else:
            for topic in weak_topics:
                st.markdown(f"**{topic['topic']}** — {topic['score']}%")
                st.progress(min(1.0, max(0.0, topic["score"] / 100.0)))

        if st.button("Generate Review Quiz", type="primary", use_container_width=True):
            navigate_to("Quizzes")

    st.divider()
    st.subheader("Recent Activity")
    tab_quizzes, tab_chats = st.tabs(["Recent Quizzes", "Recent Chat Messages"])

    with tab_quizzes:
        if not activity["quizzes"]:
            st.info("No completed quizzes yet.")
        else:
            for q in activity["quizzes"]:
                st.markdown(f"- **{q['title']}** — {q['accuracy']}% ({q['correct']}/{q['total']}) • _{q['time']}_")

    with tab_chats:
        if not activity["chats"]:
            st.info("No recent chat messages.")
        else:
            for msg in activity["chats"]:
                role_label = "You" if msg["role"] == "user" else "AI Tutor"
                st.markdown(f"- **{role_label}** ({msg['time']}): {msg['preview']}")

