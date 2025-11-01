# sleep_goal_mentor.py

import streamlit as st

# ---- Dummy LangGraph Goal Decomposer ----
# Replace with actual LangGraph API call as required for production
def decompose_goal(goal_text):
    """
    Returns a list of subtasks based on the user's high-level goal.
    Extend or swap this logic with a LangGraph agent for dynamic goal decomposition.
    """
    presets = {
        "sleep better": [
            "Set a fixed bedtime",
            "Reduce screen time before bed",
            "Create a relaxing environment",
        ],
        "improve sleep schedule": [
            "Set wake-up time",
            "Limit caffeine intake",
            "Track sleep duration",
        ],
    }
    g = goal_text.strip().lower()
    return presets.get(g, [
        "Set a bedtime",
        "Turn off devices 30 minutes before bed",
        "Write a sleep journal"
    ])

# ---- Streamlit App ----

st.set_page_config(page_title="AI Sleep Goal Mentor", layout="centered")
st.title("AI Sleep Goal Mentor")

# Initialize persistent session state variables
if "goal" not in st.session_state:
    st.session_state.goal = ""
if "subtasks" not in st.session_state:
    st.session_state.subtasks = []
if "edited_tasks" not in st.session_state:
    st.session_state.edited_tasks = []
if "tasks_checked" not in st.session_state:
    st.session_state.tasks_checked = []

# --- User Story 1: Goal Input & AI-generated Subtasks ---
st.header("Enter Your Sleep Goal")
goal_input = st.text_input("What's your sleep goal?", value=st.session_state.goal)
generate_clicked = st.button("Generate Routine")

if generate_clicked or (goal_input and goal_input != st.session_state.goal):
    st.session_state.goal = goal_input
    st.session_state.subtasks = decompose_goal(goal_input)
    st.session_state.edited_tasks = st.session_state.subtasks.copy()
    st.session_state.tasks_checked = [False] * len(st.session_state.edited_tasks)

# --- Display AI-generated subtasks ---
if st.session_state.edited_tasks:
    st.write("### Suggested Night Routine Subtasks")
    for idx, task in enumerate(st.session_state.edited_tasks):
        st.write(f"{idx + 1}. {task}")

    # --- User Story 2: Edit/Confirm Subtasks ---
    st.write("#### Edit Subtasks (click to rename or remove)")
    # Temporary containers to store edited/deleted tasks
    temp_edited_tasks = []
    temp_tasks_checked = []
    for i, subtask in enumerate(st.session_state.edited_tasks):
        cols = st.columns([5, 1])
        new_name = cols[0].text_input(f"Task {i+1}", value=subtask, key=f"edit_{i}")
        remove = cols[1].checkbox("Remove", value=False, key=f"remove_{i}")
        if not remove and new_name.strip() != "":
            temp_edited_tasks.append(new_name.strip())
            if i < len(st.session_state.tasks_checked):
                temp_tasks_checked.append(st.session_state.tasks_checked[i])
            else:
                temp_tasks_checked.append(False)
    if st.button("Save routine"):
        st.session_state.edited_tasks = temp_edited_tasks
        st.session_state.tasks_checked = temp_tasks_checked
        st.success("Routine saved! Ready for bedtime checklist.")

    # --- User Story 4: Interactive Bedtime Checklist ---
    st.write("### My Night Routine Checklist")
    all_checked = True
    for i, task in enumerate(st.session_state.edited_tasks):
        checked = st.checkbox(task, value=st.session_state.tasks_checked[i], key=f"check_{i}")
        st.session_state.tasks_checked[i] = checked
        if not checked:
            all_checked = False

    # Progress bar and completion feedback
    num_completed = sum(st.session_state.tasks_checked)
    total_tasks = len(st.session_state.tasks_checked)
    progress = num_completed / total_tasks if total_tasks else 0.0
    st.progress(progress, text=f"{num_completed}/{total_tasks} tasks completed")

    if all_checked and total_tasks:
        st.success("Congrats! You’ve completed your sleep routine for today.")
