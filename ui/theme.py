"""Custom CSS styles and UI badge helpers for the Streamlit Adaptive AI Tutor."""

from __future__ import annotations

import streamlit as st

MODE_META: dict[str, dict[str, str]] = {
    "NORMAL": {
        "label": "Normal",
        "subtitle": "Exploration & Study Planning",
        "color": "#6366f1",
        "bg": "rgba(99, 102, 241, 0.12)",
    },
    "TEACHER": {
        "label": "Teacher",
        "subtitle": "Core Learning & Deep Clarity",
        "color": "#3b82f6",
        "bg": "rgba(59, 130, 246, 0.12)",
    },
    "REVISION": {
        "label": "Revision",
        "subtitle": "Memory Compression & Recall",
        "color": "#a855f7",
        "bg": "rgba(168, 85, 247, 0.12)",
    },
    "EXAM": {
        "label": "Exam",
        "subtitle": "Rigorous Bloom's Testing",
        "color": "#f97316",
        "bg": "rgba(249, 115, 22, 0.12)",
    },
}

SUGGESTED_PROMPTS: dict[str, list[tuple[str, str]]] = {
    "NORMAL": [
        ("How to Use", "I'm new here! How do I use this app and its modes effectively?"),
        ("Plan Day", "Hey! Can you help me plan my day practically?"),
        ("Release Stress", "I'm feeling a bit stressed. Can we chat to clear my mind?"),
        ("Study Routine", "Let's create a solid, non-overwhelming study routine."),
    ],
    "TEACHER": [
        ("Explain Again", "Explain this again differently."),
        ("Key Points", "What are the most important key points?"),
        ("Test Me", "Ask me a question to test my knowledge."),
        ("Mistakes", "What are common mistakes students make here?"),
    ],
    "REVISION": [
        ("Short Notes", "Give me ultra short notes on this."),
        ("Formula Sheet", "Create a formula or fact sheet for this."),
        ("Memory Tricks", "Give me a memory trick to remember this."),
        ("Weak Areas", "Help me review my weak areas on this topic."),
    ],
    "EXAM": [
        ("Start Quiz", "Ask me a challenging application question on this material."),
        ("Steps", "Show me the solution steps for these problems."),
        ("Exam Tricks", "What common exam traps appear in this material?"),
        ("Most Asked", "What are the highest-yield concepts to test here?"),
    ],
}


def inject_global_styles() -> None:
    """Inject clean styling for cards, mode pills, and metric containers."""
    st.markdown(
        """
        <style>
        .tutor-pill {
            display: inline-block;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.01em;
        }
        .tutor-card {
            border: 1px solid rgba(148, 163, 184, 0.22);
            border-radius: 14px;
            padding: 1rem 1.2rem;
            background: rgba(255, 255, 255, 0.03);
            margin-bottom: 0.75rem;
        }
        .tutor-banner {
            border: 1px solid rgba(99, 102, 241, 0.35);
            background: rgba(99, 102, 241, 0.08);
            border-radius: 12px;
            padding: 0.7rem 1rem;
            margin-bottom: 0.75rem;
        }
        .stButton > button {
            border-radius: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
