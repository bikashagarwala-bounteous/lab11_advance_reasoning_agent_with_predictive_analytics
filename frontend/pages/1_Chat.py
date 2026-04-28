import streamlit as st
from components.theme import apply_theme
from components.sidebar import render_sidebar
from utils.api import post_chat
from utils.state import init_session

st.set_page_config(page_title="Chat Advisor", page_icon=":speech_balloon:", layout="wide")
apply_theme()
render_sidebar()
init_session()

st.title("Chat Advisor")
st.caption("Ask any business question. The advisor explores multiple reasoning paths before answering.")

summary_every = 5
current_turn = st.session_state.get("last_turn", 0)
turns_until = summary_every - (current_turn % summary_every) if current_turn % summary_every != 0 else summary_every

st.markdown(
    f"""
    <div class="advisor-session-strip">
        <div>
            <div class="advisor-kicker">Session</div>
            <div class="advisor-value">{st.session_state.session_id}</div>
        </div>
        <div>
            <div class="advisor-kicker">Turn</div>
            <div class="advisor-value">{current_turn}</div>
        </div>
        <div>
            <div class="advisor-kicker">Auto-summary</div>
            <div class="advisor-value">In {turns_until} turn(s)</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

title_col, action_col = st.columns([5, 1])
with title_col:
    st.subheader("Conversation")
with action_col:
    if st.button("Clear", width='stretch'):
        st.session_state.messages = []
        st.session_state.last_reasoning = []
        st.session_state.last_summary = None
        st.rerun()

chat_container = st.container(height=560)
with chat_container:
    if not st.session_state.messages:
        st.info("Start with a question like: Which KPI should we prioritize this week?")

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

if st.session_state.last_summary:
    st.info(f"**Auto-summary generated at turn {st.session_state.get('last_turn', '?')}:** {st.session_state.last_summary}")

with st.expander("Reasoning trace", expanded=False):
    st.caption("How the advisor reached its answer this turn.")

    if not st.session_state.last_reasoning:
        st.info("Send a message to see the reasoning process.")
    else:
        steps = st.session_state.last_reasoning
        best_score = max(s["score"] for s in steps)

        for step in sorted(steps, key=lambda x: x["score"], reverse=True):
            is_best = step["score"] == best_score
            score_pct = int(step["score"] * 100)
            label = "Best path" if is_best else f"Branch {step['branch']}"

            with st.container(border=True):
                top = st.columns([4, 1])
                top[0].markdown(f"**{label}**")
                top[1].markdown(f"**{score_pct}%**")
                st.progress(score_pct / 100)
                st.markdown(step["thought"])

                if is_best:
                    st.success("This branch was used to generate the final answer.")

user_input = st.chat_input("Ask a business question...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})

    with st.spinner("Thinking through the options..."):
        try:
            result = post_chat(st.session_state.session_id, user_input)
        except Exception as e:
            st.error(f"Error: {e}")
            st.stop()

    st.session_state.messages.append({"role": "assistant", "content": result["reply"]})
    st.session_state.last_reasoning = result.get("reasoning_steps", [])
    st.session_state.last_turn = result["turn_number"]

    if result.get("summary_generated"):
        st.session_state.last_summary = result.get("summary")

    st.rerun()
