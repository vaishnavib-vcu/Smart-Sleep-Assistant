import streamlit as st
from typing import List
from langchain_google_genai import ChatGoogleGenerativeAI
import os
from dotenv import load_dotenv

# --- 0. Load environment variables ---
load_dotenv()
GENAI_KEY = os.getenv("GOOGLE_API_KEY")

if not GENAI_KEY:
    st.error("FATAL ERROR: GOOGLE_API_KEY not set in .env")
    st.stop()

# --- 1. Initialize LLM ---
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    google_api_key=GENAI_KEY,
    temperature=0.4
)

# --- 2. Function to generate plan ---
def generate_plan(goal: str, max_subtasks: int) -> List[str]:
    """
    Generate a list of actionable subtasks for the given goal.
    Returns a list of strings (chat-style tasks).
    """
    prompt = (
        f"You are an assistant that helps users achieve goals. "
        f"Decompose the following goal into exactly {max_subtasks} concise, actionable subtasks. "
        f"Number them 1, 2, 3, etc., and include estimated duration in minutes and priority (High/Medium/Low). "
        f"Do NOT include headings, introductions, or extra text. Only output the tasks in chat-style lines.\n\n"
        f"Goal: {goal}"
    )
    try:
        response = llm.invoke(prompt).content.strip()
        tasks = [line for line in response.split("\n") if line.strip()]
        return tasks
    except Exception as e:
        return [f"Error generating plan: {e}"]

# --- 3. Streamlit UI ---
st.set_page_config(page_title="🌙 AI Goal Mentor", layout="centered")
st.title("🌙 AI Goal Mentor — Iteration 1")
st.write("Decompose a high-level goal into actionable subtasks and track your progress.")

# --- 4. Initialize session state ---
if "plan" not in st.session_state:
    st.session_state.plan = []
if "completed" not in st.session_state:
    st.session_state.completed = set()

# --- 5. Inputs ---
goal_input = st.text_input("Enter your high-level goal:", "")
max_subtasks_input = st.number_input(
    "Maximum subtasks to generate:", min_value=1, max_value=20, value=3
)

# --- 6. Generate Plan Button ---
if st.button("Generate Plan"):
    if not goal_input.strip():
        st.warning("Please enter a goal first.")
    else:
        with st.spinner("Generating your personalized plan... Please wait ⏳"):
            plan = generate_plan(goal_input.strip(), int(max_subtasks_input))
        st.session_state.plan = plan
        st.session_state.completed = set()  # reset progress

# --- 7. Display Plan if available ---
if st.session_state.plan:
    st.markdown("✨ **Here's your personalized plan:**")
    for task in st.session_state.plan:
        st.write(f"💬 {task}")

    # --- 8. Task Tracker ---
    st.markdown("✅ **Mark Tasks Complete**")
    for i, task in enumerate(st.session_state.plan):
        checked = st.checkbox(task, key=f"task_{i}", value=(task in st.session_state.completed))
        if checked:
            st.session_state.completed.add(task)
        else:
            st.session_state.completed.discard(task)

    # --- 9. Progress Display ---
    progress = len(st.session_state.completed)
    total = len(st.session_state.plan)
    st.write(f"**Progress:** {progress}/{total} tasks completed ✅")
