import streamlit as st

# --- Streamlit Page Config ---
st.set_page_config(
    page_title="🌙 AI Goal Mentor — Iteration 1",
    page_icon="🌙",
    layout="centered"
)

st.title("🌙 AI Goal Mentor — Iteration 1")
st.write("Decompose a high-level goal into actionable subtasks and track your progress.")

# --- Initialize Session State ---
if "tasks" not in st.session_state:
    st.session_state.tasks = []
if "completed" not in st.session_state:
    st.session_state.completed = set()

# --- User Input ---
goal = st.text_input("Enter your high-level goal:")
max_subtasks = st.number_input(
    "Maximum subtasks to generate:",
    min_value=1,
    max_value=10,
    value=3,
    step=1
)

# --- Generate Plan Button ---
if st.button("Generate Plan"):
    # Example static tasks (replace with LLM integration later)
    sample_tasks = [
        {"task": "Set a consistent bedtime and wake-up time (even on weekends)", "duration": "10 min", "priority": "High"},
        {"task": "Create a relaxing pre-sleep routine (reading, meditation)", "duration": "15 min", "priority": "High"},
        {"task": "Optimize bedroom environment (dark, quiet, cool)", "duration": "20 min", "priority": "Medium"},
        {"task": "Limit screen time before bed", "duration": "10 min", "priority": "High"},
        {"task": "Watch caffeine and alcohol intake in the evening", "duration": "5 min", "priority": "Medium"},
        {"task": "Incorporate relaxation techniques (deep breathing, meditation)", "duration": "10 min", "priority": "Medium"},
        {"task": "Consider a warm bath or shower 30 min before bed", "duration": "30 min", "priority": "Medium"},
        {"task": "Prepare for the next day (clothes, lunch, to-do list)", "duration": "15 min", "priority": "Low"},
        {"task": "Review and adjust routine weekly", "duration": "10 min", "priority": "Low"},
    ]
    st.session_state.tasks = sample_tasks[:max_subtasks]
    st.session_state.completed = set()  # Reset progress

# --- Display Tasks ---
if st.session_state.tasks:
    st.subheader("🧭 Your Personalized Night Routine Plan:")

    for i, t in enumerate(st.session_state.tasks):
        checked = st.checkbox(
            f"{i+1}. {t['task']} — {t['duration']} — {t['priority']}",
            key=f"task_{i}",
            value=(i in st.session_state.completed)
        )
        if checked:
            st.session_state.completed.add(i)
        else:
            st.session_state.completed.discard(i)

    # --- Progress Tracker ---
    total = len(st.session_state.tasks)
    completed = len(st.session_state.completed)
    st.progress(completed / total)
    st.write(f"Progress: {completed}/{total} tasks completed ✅")

    # Optional: Congratulatory message
    if completed == total and total > 0:
        st.success("🎉 All tasks completed! Great job maintaining your night routine!")
else:
    st.info("Enter a goal and click 'Generate Plan' to get started!")
