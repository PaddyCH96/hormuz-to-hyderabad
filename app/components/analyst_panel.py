"""
Analyst Chat Panel — collapsible sidebar component for natural language queries.

Renders as a Streamlit expander in the sidebar, accessible from any dashboard page.
Sessions persist within a Streamlit session (st.session_state).
"""
import streamlit as st

from app.models.analyst import Conversation
from app.services.rag_service import RagService


def render_analyst_panel() -> None:
    """
    Collapsible sidebar chat panel.

    Maintains conversation in st.session_state['analyst_conversation'].
    Uses RagService for the RAG backend.
    Context injection: current page name from st.session_state.get('current_page', '').
    Scenario context: st.session_state.get('scenario_name') when on scenario page.
    """
    with st.sidebar:
        with st.expander("Ask the Analyst 💬", expanded=False):
            if "analyst_conversation" not in st.session_state:
                st.session_state["analyst_conversation"] = Conversation()

            conv: Conversation = st.session_state["analyst_conversation"]

            display_msgs = conv.get_history(12)
            for msg in display_msgs:
                with st.chat_message(msg.role):
                    st.markdown(msg.content)
                    if msg.citations:
                        with st.expander("Sources", expanded=False):
                            for c in msg.citations:
                                st.caption(f"- {c}")

            query = st.chat_input("Ask about scenarios, sectors, methodology...")

            if query:
                page_ctx = st.session_state.get("current_page", "")
                scen_ctx = st.session_state.get("scenario_name", None)

                rag = RagService()
                answer, citations = rag.answer(query, page_ctx, scen_ctx, conversation=conv)

                # Streamlit re-runs immediately after chat_input submission;
                # the display loop above will now include the new messages.
                st.rerun()

            st.divider()

            col1, col2 = st.columns(2)
            with col1:
                if st.button("🗙 New Topic", use_container_width=True):
                    st.session_state["analyst_conversation"] = Conversation()
                    st.rerun()
            with col2:
                export_md = conv.to_markdown()
                st.download_button(
                    "📤 Export",
                    export_md,
                    file_name="analyst_chat.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
