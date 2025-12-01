import streamlit as st
import os
import json
import pandas as pd
from datetime import datetime, timedelta
import re
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai import GoogleGenerativeAI

# ============================================================
# 1. Configuration and Initialization
# ============================================================
# Load API key from .env
load_dotenv()
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

if not GOOGLE_API_KEY:
    # Use a mock key for running locally if not found, or stop in a production environment
    # In the Canvas environment, the key is provided via runtime injection.
    pass

# Initialize LLM Configuration (Reusable across structured/unstructured calls)
llm_config = {
    "model": "gemini-2.5-flash",
    "google_api_key": GOOGLE_API_KEY,
    "temperature": 0.3
}
llm = ChatGoogleGenerativeAI(**llm_config)

# Initialize Session State
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None
if "latest_prompt" not in st.session_state:
    st.session_state.latest_prompt = "N/A"
if "confidence" not in st.session_state:
    st.session_state.confidence = None
if "tasks_from_ai" not in st.session_state:
    st.session_state.tasks_from_ai = []
if "is_goal_actionable" not in st.session_state:
    st.session_state.is_goal_actionable = None
if "clarification_feedback" not in st.session_state:
    st.session_state.clarification_feedback = ""

# ============================================================
# 2. JSON Data Handling and Persistence
# ============================================================
DATA_FILE = "sleep_data.json"

DEFAULT_DATA = {
    "bedtime": "23:00",
    "wake_time": "07:00",
    "user_routine_tasks": [],
    "completed_days": {},
    "motivational_quotes": [],
    "autonomy_level": "Passive",
    "progress": {}
}

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            data = json.load(f)
    except:
        # If file doesn't exist or is invalid JSON, start with defaults
        data = DEFAULT_DATA.copy()

    # Auto-fix missing keys for robustness
    for key, value in DEFAULT_DATA.items():
        if key not in data:
            data[key] = value

    # Ensure all tasks have a 'completed' field for the daily checklist
    for task in data.get("user_routine_tasks", []):
        if "completed" not in task:
            task["completed"] = False

    # Save the cleaned/fixed data immediately
    save_data(data)
    return data

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

data = load_data()

# ============================================================
# 3. Utility Functions for Task Management (US 2 & US 4)
# ============================================================

def generate_task_id():
    # Use a high-resolution timestamp for unique IDs
    return f"task-{datetime.now().timestamp()}"

def add_custom_task(new_task_text):
    if new_task_text.strip():
        data["user_routine_tasks"].append({
            "id": generate_task_id(),
            "text": new_task_text.strip(),
            "completed": False
        })
        save_data(data)
        st.toast(f"Added custom task: '{new_task_text}'")

def delete_routine_task(task_id):
    data["user_routine_tasks"] = [
        t for t in data["user_routine_tasks"] if t["id"] != task_id
    ]
    save_data(data)
    st.session_state.editing_id = None # Ensure we exit editing mode if we delete the task being edited
    st.toast("Task deleted.")

def save_edited_task(task_id, new_text):
    if not new_text.strip():
        st.warning("Task cannot be empty.")
        return

    for task in data["user_routine_tasks"]:
        if task["id"] == task_id:
            task["text"] = new_text.strip()
            break

    save_data(data)
    st.session_state.editing_id = None
    st.toast("Task saved.")

def confirm_ai_tasks():
    # US 2: Save the generated tasks as the user's routine
    for t_text in st.session_state.tasks_from_ai:
        data["user_routine_tasks"].append({
            "id": generate_task_id(),
            "text": t_text,
            "completed": False
        })
    save_data(data)
    st.session_state.tasks_from_ai = [] # Clear temporary storage
    st.session_state.confidence = None
    st.session_state.is_goal_actionable = None
    st.session_state.clarification_feedback = ""
    st.toast("AI-generated routine saved and activated!")

def update_task_completion(task_id, is_completed):
    for task in data["user_routine_tasks"]:
        if task["id"] == task_id:
            task["completed"] = is_completed
            break
    save_data(data)

# NEW: Function to clear the task list explicitly
def clear_routine_tasks():
    data["user_routine_tasks"] = []
    save_data(data)
    st.toast("Routine cleared. Start fresh with a new goal!")
    st.rerun()

# Reset daily completion status when the day changes
def reset_daily_status_if_needed():
    today = datetime.now().strftime("%Y-%m-%d")
    last_run_day = data["progress"].get("last_run_day")

    if last_run_day != today:
        # Reset all tasks to incomplete for the new day
        for task in data["user_routine_tasks"]:
            task["completed"] = False
        data["progress"]["last_run_day"] = today
        save_data(data)

reset_daily_status_if_needed()

# ============================================================
# 4. JSON Robust Parsing Utility
# ============================================================
def extract_json_string(text):
    """
    Extracts the clean JSON object string from text that may contain
    markdown fences (```json) or conversational preamble/postamble.
    """
    # Pattern to find a JSON block potentially wrapped in markdown fences
    # This specifically looks for { ... } or [ ... ] structures
    match = re.search(r'```json\s*(\{[\s\S]*\}\s*|\[[\s\S]*\]\s*)```', text, re.IGNORECASE)
    if match:
        # If markdown fence is found, return the content inside
        return match.group(1).strip()

    # Fallback: Look for the first occurrence of '{' and the last '}'
    # This is a less safe fallback but handles cases where the model
    # just adds preamble text without fences.
    start_index = text.find('{')
    end_index = text.rfind('}')

    if start_index != -1 and end_index != -1 and end_index > start_index:
        return text[start_index:end_index + 1].strip()

    return text.strip() # Return original text if nothing is found (will likely fail json.loads)


# ============================================================
# 5. STREAMLIT UI CONFIG
# ============================================================
st.set_page_config(
    page_title="🌙 AI Goal Mentor – Iteration 2",
    layout="centered"
)

# Custom CSS for better aesthetics and task list appearance
st.markdown("""
<style>
/* Streamlit Main Container Styling */
.stApp {
    background-color: #f7f9fc;
}

/* Header and Title Styling */
h1 {
    color: #3b82f6; /* Blue for primary focus */
    text-align: center;
    border-bottom: 2px solid #e5e7eb;
    padding-bottom: 10px;
    margin-top: 0;
}
h2 {
    color: #1f2937;
    margin-top: 20px;
}
h3 {
    color: #4b5563;
}

/* Task List Styling (using columns and markdown) */
.st-emotion-cache-1r6ch9b { /* Target the Streamlit columns container */
    padding: 0px 5px; /* Reduce column padding */
}

/* Customize buttons for cleaner look */
.stButton>button {
    border-radius: 8px;
    padding: 6px 12px;
    font-weight: 500;
    transition: all 0.2s;
}

/* Style for the progress bar */
.stProgress > div > div > div > div {
    background-color: #10b981; /* Green color */
    border-radius: 10px;
}

/* Info and success boxes */
.stAlert {
    border-radius: 8px;
}

/* Custom styles for completed tasks */
.completed-task {
    text-decoration: line-through;
    color: #6b7280; /* Grayed out */
    font-style: italic;
    padding: 8px 0;
    margin-left: 5px;
}
.active-task {
    font-weight: 500;
    color: #1f2937;
    padding: 8px 0;
    margin-left: 5px;
}
</style>
""", unsafe_allow_html=True)


st.title("🌙 AI Goal Mentor — Iteration 2")
st.caption("A tool for building a consistent sleep routine.")

# ============================================================
# User Settings (US 3 & Autonomy Control)
# ============================================================
st.header("⚙️ User Settings")

col_time, col_autonomy = st.columns(2)

# US 3: Bedtime and Wake-up Time Scheduling
with col_time:
    st.subheader("⏰ Schedule (US 3)")

    # --- FIX APPLIED HERE: Robust time parsing ---
    # Convert string "HH:MM" to datetime.time for st.time_input, with robust fallback
    try:
        current_bedtime = datetime.strptime(data["bedtime"], "%H:%M").time()
    except ValueError:
        st.warning("Time format error detected in saved data. Resetting bedtime to default.")
        current_bedtime = datetime.strptime(DEFAULT_DATA["bedtime"], "%H:%M").time()

    try:
        current_wake_time = datetime.strptime(data["wake_time"], "%H:%M").time()
    except ValueError:
        st.warning("Time format error detected in saved data. Resetting wake time to default.")
        current_wake_time = datetime.strptime(DEFAULT_DATA["wake_time"], "%H:%M").time()
    # ---------------------------------------------

    new_bedtime = st.time_input("Desired Bedtime", value=current_bedtime, key="bedtime_input")
    new_wake_time = st.time_input("Desired Wake-up Time", value=current_wake_time, key="wake_time_input")

    if (new_bedtime.strftime("%H:%M") != data["bedtime"] or
        new_wake_time.strftime("%H:%M") != data["wake_time"]):

        data["bedtime"] = new_bedtime.strftime("%H:%M")
        data["wake_time"] = new_wake_time.strftime("%H:%M")
        save_data(data)
        st.toast("Schedule updated!")

# Autonomy Control (NEW Iteration 2 Requirement)
with col_autonomy:
    st.subheader("🤖 Mentor Autonomy")

    # UI to allow users to control the mentor's autonomy level
    autonomy_options = ["Passive", "Directive"]
    new_autonomy_level = st.radio(
        "Mentor Mode:",
        options=autonomy_options,
        index=autonomy_options.index(data["autonomy_level"]),
        key="autonomy_level_select",
        horizontal=True,
        help="Passive: Gentle suggestions. Directive: Firm, action-oriented advice."
    )

    if new_autonomy_level != data["autonomy_level"]:
        data["autonomy_level"] = new_autonomy_level
        save_data(data)
        st.toast(f"Mentor mode set to {new_autonomy_level}.")

st.divider()

# ============================================================
# Goal Breakdown (User Story 1) - INCLUDING VAGUENESS CHECK
# ============================================================
st.header("🎯 Goal Breakdown & Plan Generation (US 1)")

goal_text = st.text_input("Enter your high-level sleep goal:", key="goal_input", placeholder="e.g., Get better quality sleep")

col_tasks, col_plan = st.columns([0.3, 0.7])
with col_tasks:
    num_tasks = st.number_input("How many subtasks?", min_value=1, max_value=10, value=3, key="num_tasks_input")

with col_plan:
    st.markdown("<div style='height: 30px;'></div>", unsafe_allow_html=True) # Spacer
    if st.button("Generate Routine Plan with AI ✨", use_container_width=True):
        if not goal_text.strip():
            st.warning("Please enter a goal before generating a plan.")
        else:
            # --- START OF PROMPT REFINEMENT FOR PERSONALIZATION ---
            existing_tasks_text = ", ".join([t['text'] for t in data.get("user_routine_tasks", [])])

            prompt = f"""
            You are generating a routine plan based on the user's goal.
            User's Target Bedtime: {data['bedtime']}
            User's Target Wake Time: {data['wake_time']}
            Existing Routine Tasks (Avoid generating duplicates): {existing_tasks_text if existing_tasks_text else 'None'}

            Analyze the following goal.
            1. If the goal is too vague (e.g., "be better", "be happier") or non-actionable, set "is_actionable" to false, provide constructive "feedback" on how to refine it, and leave "tasks" as an empty array.
            2. If the goal is actionable, set "is_actionable" to true, set "feedback" to an empty string, and break it down into {num_tasks} short, actionable subtasks suitable for a nightly sleep routine that aligns with their set times and is not a duplicate of their existing tasks.
            3. Provide a single word confidence rating (e.g., 'High', 'Medium', or 'Low') for how well the goal was broken down/analyzed.

            Example Actionable JSON structure (MUST be wrapped in ```json tags):
            ```json
            {{"is_actionable": true, "confidence": "High", "feedback": "", "tasks": ["1. Task description", "2. Another task"]}}
            ```

            Example Vague JSON structure (MUST be wrapped in ```json tags):
            ```json
            {{"is_actionable": false, "confidence": "Low", "feedback": "Your goal is too vague. Please specify a measurable target, like 'reduce screen time before bed' or 'sleep 8 hours'.", "tasks": []}}
            ```

            Goal: {goal_text}
            """
            # --- END OF PROMPT REFINEMENT FOR PERSONALIZATION ---

            st.session_state.latest_prompt = prompt # Store prompt for explainability

            # Use GoogleGenerativeAI for structured output
            llm_structured = GoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=GOOGLE_API_KEY, temperature=0.3)

            with st.spinner("Analyzing goal and generating structured plan..."):
                try:
                    # FIX: We now use a more robust parsing method after invoking the LLM.
                    response = llm_structured.invoke(
                        prompt,
                        # Note: response_mime_type should ideally enforce clean JSON,
                        # but we still guard against LLM drift.
                        config={
                            "response_mime_type": "application/json",
                            "response_schema": {
                                "type": "OBJECT",
                                "properties": {
                                    "is_actionable": {"type": "BOOLEAN"},
                                    "confidence": {"type": "STRING"},
                                    "feedback": {"type": "STRING"},
                                    "tasks": {"type": "ARRAY", "items": {"type": "STRING"}}
                                }
                            }
                        }
                    )

                    # 1. Extract the raw text content
                    if hasattr(response, 'text'):
                        raw_response_text = response.text
                    else:
                        raw_response_text = str(response)

                    # 2. Use the robust utility to extract clean JSON
                    json_string = extract_json_string(raw_response_text)

                    # 3. Safely load the clean JSON string
                    result = json.loads(json_string)

                    # Update session state with results
                    st.session_state.tasks_from_ai = result.get("tasks", [])
                    st.session_state.confidence = result.get("confidence", "Unknown")
                    st.session_state.is_goal_actionable = result.get("is_actionable", False)
                    st.session_state.clarification_feedback = result.get("feedback", "")

                    if not st.session_state.is_goal_actionable:
                        st.error(f"🚨 CLARIFICATION NEEDED: {st.session_state.clarification_feedback}")
                    elif not st.session_state.tasks_from_ai:
                        st.error("AI failed to return structured tasks. Please try again.")

                except Exception as e:
                    # Capture the potentially messy string that caused the error
                    debug_info = f"Attempted to parse: '{json_string}'"
                    st.error(f"Error during LLM structured generation: str object cannot be parsed. Original error: {e}")
                    st.code(debug_info) # Display the string that failed to parse
                    st.session_state.tasks_from_ai = []
                    st.session_state.confidence = "Error"
                    st.session_state.is_goal_actionable = False
                    st.session_state.clarification_feedback = ""

# Explainability View (NEW Iteration 2 Requirement)
with st.expander("❓ AI Reasoning Trace"):
    st.caption("The prompt sent to the LLM for the last plan generation:")
    st.code(st.session_state.latest_prompt, language="markdown")

    # Display the full JSON output for transparency
    if st.session_state.is_goal_actionable is not None:
        st.caption("AI-Parsed Output:")
        st.json({
            "is_actionable": st.session_state.is_goal_actionable,
            "confidence": st.session_state.confidence,
            "feedback": st.session_state.clarification_feedback,
            "tasks": st.session_state.tasks_from_ai
        })

# Display resulting tasks for review
if st.session_state.is_goal_actionable == True and st.session_state.tasks_from_ai:
    st.subheader("Review Proposed Subtasks:")

    # Confidence Cue (NEW Iteration 2 Requirement)
    if st.session_state.confidence:
        confidence = st.session_state.confidence.lower()
        if confidence == "high":
            st.markdown(f"**Confidence:** :green[**{st.session_state.confidence}**] (Looks solid! 👍)")
        elif confidence == "medium":
            st.markdown(f"**Confidence:** :orange[**{st.session_state.confidence}**] (Review and edit as needed. ✏️)")
        else:
            st.markdown(f"**Confidence:** :red[**{st.session_state.confidence}**] (Review tasks carefully, or refine your goal. ⚠️)")


    for i, t in enumerate(st.session_state.tasks_from_ai):
        st.write(f"• {t}")

    # US 2: Confirmation button
    if st.button("✅ Confirm & Add to Routine (US 2)", use_container_width=True):
        confirm_ai_tasks()

st.divider()

# ============================================================
# Daily Routine Checklist (US 4 & US 2)
# ============================================================
st.header("📋 Daily Routine Checklist (US 4)")
st.markdown(f"Goal: **Bedtime** at {data['bedtime']} | **Wake-up** at {data['wake_time']}")

# Add Custom Task Input
col_add_input, col_add_button, col_clear = st.columns([0.65, 0.15, 0.2])
with col_add_input:
    custom_task_text = st.text_input("Add a custom task to your routine:", key="custom_task_input", label_visibility="collapsed", placeholder="e.g., Make tea and stretch (Click + to add)")

with col_add_button:
    st.markdown("<div style='height: 32px;'></div>", unsafe_allow_html=True) # Align button
    if st.button("➕ Add", help="Add Task", use_container_width=True):
        add_custom_task(custom_task_text)
        st.session_state["custom_task_input"] = "" # Clear input after adding
        st.rerun() # Rerun to clear the input field visually

with col_clear:
    st.markdown("<div style='height: 32px;'></div>", unsafe_allow_html=True) # Align button
    # NEW: Button to explicitly clear the routine
    if st.button("❌ Clear Routine", help="Removes all tasks and starts your routine list fresh.", use_container_width=True):
        clear_routine_tasks()

routine_tasks = data["user_routine_tasks"]
total_count = len(routine_tasks)
checked_count = sum(1 for t in routine_tasks if t["completed"])
daily_progress = checked_count / total_count if total_count > 0 else 0.0
today = datetime.now().strftime("%Y-%m-%d")

if routine_tasks:
    st.subheader("Today's Tasks:")

    # Interactive checklist loop (US 4 & US 2)
    for task in routine_tasks:
        task_id = task["id"]
        is_editing = st.session_state.editing_id == task_id

        # Use columns for a clean, aligned look
        col_check, col_text, col_edit, col_delete = st.columns([0.1, 0.6, 0.15, 0.15])

        with col_check:
            # Task completion checkbox (US 4)
            st.checkbox("", value=task["completed"], key=f"check_{task_id}",
                        on_change=update_task_completion, args=(task_id, not task["completed"]),
                        disabled=is_editing, label_visibility="collapsed")

        with col_text:
            if is_editing:
                # Text input for editing (US 2)
                edited_text = st.text_input("Edit Task:", value=task["text"], key=f"edit_text_{task_id}", label_visibility="collapsed")
            else:
                # Display task text with conditional styling
                task_class = "completed-task" if task["completed"] else "active-task"
                st.markdown(f"<p class='{task_class}'>{task['text']}</p>", unsafe_allow_html=True)

        with col_edit:
            if is_editing:
                # Save button (US 2)
                if st.button("💾 Save", key=f"save_{task_id}", help="Save task", use_container_width=True):
                    save_edited_task(task_id, edited_text)
                    st.rerun()
            else:
                # Edit button (US 2)
                if st.button("✏️ Edit", key=f"edit_{task_id}", help="Edit task", disabled=st.session_state.editing_id is not None, use_container_width=True):
                    st.session_state.editing_id = task_id
                    st.rerun()

        with col_delete:
            if is_editing:
                # Cancel button
                if st.button("❌ Cancel", key=f"cancel_{task_id}", help="Cancel editing", use_container_width=True):
                    st.session_state.editing_id = None
                    st.rerun()
            else:
                # Delete button (US 2)
                st.button("🗑️ Delete", key=f"delete_{task_id}", on_click=delete_routine_task, args=(task_id,), help="Delete task", disabled=st.session_state.editing_id is not None, use_container_width=True)

else:
    st.info("Your daily routine is empty. Generate one from the Goal Breakdown above or add a custom task.")

st.markdown(f"**Overall Daily Progress:** {checked_count} / {total_count} tasks completed")
st.progress(daily_progress)

# Mark the day complete if all tasks are done (US 4)
if daily_progress == 1.0 and total_count > 0:
    data["completed_days"][today] = "done"
    save_data(data)
    st.balloons()
    # US 9 Scenario: Positive message of reinforcement
    st.success("Routine completed! Excellent work on your sleep goal 🎉")
else:
    # If tasks exist but aren't complete, it's 'in progress'
    if total_count > 0:
        data["completed_days"][today] = "in progress"
    else:
        # If no tasks exist, we mark it as 'not done' or missing for reporting
        data["completed_days"][today] = "missing"
    save_data(data)

st.divider()

# ============================================================
# Weekly Progress, Alerts, and Motivation (US 5, 8, 6)
# ============================================================
st.header("📊 Weekly Progress & Mentor Feedback")

# 1. Prepare data for the last 7 days (US 5)
date_format = "%Y-%m-%d"
weekly_data = []
weekly_summary_list = [] # List to store detailed per-day status for the LLM

# Get the last 7 days, including today
for i in range(7):
    date = (datetime.now() - timedelta(days=i)).strftime(date_format)
    is_today = i == 0

    status = data["completed_days"].get(date, "missing")

    # Determine the numerical value for plotting and the display status
    if status == "done":
        completion_value = 1
        summary_text = "Completed"
    elif status == "in progress" and is_today:
        completion_value = 0.5 # Partially done for today

    # NEW: If status is 'missing' or 'in progress' from a past day, it's counted as 0
    elif status == "in progress" and not is_today:
        completion_value = 0
        summary_text = "Incomplete"
    else: # Incomplete past day, missing data
        completion_value = 0
        summary_text = "Incomplete"


    weekly_data.append({
        "Day": date,
        "Completion Status": completion_value,
    })

    # Store data for the LLM report
    if not is_today:
        weekly_summary_list.append(f"Day {7-i}: {date} - Status: {summary_text}")


# Reverse the list so the chart runs oldest (left) to newest (right)
weekly_data.reverse()
df_weekly = pd.DataFrame(weekly_data)

# Weekly summary (US 5) calculation
completed_count_week = df_weekly["Completion Status"].apply(lambda x: 1 if x == 1 else 0).sum()
# Calculate overall consistency percentage based on 7 days
avg_progress = (completed_count_week / 7) * 100

# US 7: Consistency Alert (Scenario 2) - Making behavior predictable
consistency_level = "Excellent" if completed_count_week >= 6 else \
                    "Good" if completed_count_week >= 4 else \
                    "Needs Improvement"

if consistency_level == "Needs Improvement":
    st.error(f"❌ **Alert (US 7): Low Consistency!** You've completed **{completed_count_week} out of 7** days fully. Your current consistency is **{avg_progress:.1f}%**. Consider using the 'Get Tip' button for specific suggestions.")
elif consistency_level == "Excellent":
    st.success(f"🎉 **Habit Strength Alert**: Excellent consistency this week! You completed **{completed_count_week} out of 7** days fully. Keep up the great work.")
else:
    st.info(f"👍 **Progress Alert**: Good consistency this week! You completed **{completed_count_week} out of 7** days fully. Let's aim higher next week!")


st.subheader("Weekly Consistency Dashboard (US 5)")
st.caption("Bar height reflects daily status: 1.0 (Completed), 0.5 (In Progress Today), 0.0 (Incomplete/Missing/Past 'In Progress').")

# 2. Visualization
st.bar_chart(
    df_weekly,
    x="Day",
    y="Completion Status",
    color="#10b981", # Tailwind-like green
    height=250
)

st.markdown("---")
st.subheader(f"Overall Weekly Score: {completed_count_week} / 7 days")
st.caption(f"Weekly Consistency: **{avg_progress:.1f}%**")

# Motivational Feedback and Reports (US 6, 8, 9)

col_tip, col_report = st.columns(2)

with col_tip:
    # Personalized Feedback (US 6)
    if st.button("💡 Get Personalized Daily Tip (US 6)", use_container_width=True):

        prompt = f"""
        You are an AI Goal Mentor. Your role is to provide personalized feedback and suggestions to the user.
        User's Weekly Sleep Consistency: {completed_count_week}/7 days ({avg_progress:.1f}%).
        Consistency Level: {consistency_level}.
        Mentor Autonomy: {data['autonomy_level']}.

        Write a concise, 3-4 sentence message following these rules:
        1. Acknowledge the current consistency.
        2. Provide one specific, actionable suggestion for improvement, or praise, depending on the Consistency Level.
        3. If Autonomy is 'Directive' and Consistency is 'Needs Improvement', the suggestion should be firm and action-oriented (e.g., 'You must simplify your routine immediately').
        4. If Autonomy is 'Passive' and Consistency is 'Needs Improvement', the suggestion should be gentle and framed as a choice (e.g., 'Would you like to try simplifying your routine, or adjust your bedtime?').
        """
        st.session_state.latest_prompt = prompt

        llm_non_structured = ChatGoogleGenerativeAI(**llm_config)

        try:
            with st.spinner("Analyzing progress and generating advice..."):
                reply = llm_non_structured.invoke(prompt).content
            st.info(reply)
        except Exception as e:
            st.error(f"LLM Error: {e}")

with col_report:
    # Detailed Weekly Reflection Report (US 8)
    if st.button("📝 Generate Weekly Reflection Report (US 8)", use_container_width=True):

        weekly_data_for_llm = "\n".join(weekly_summary_list)

        report_prompt = f"""
        You are an AI Goal Mentor specializing in reflection. Generate a structured Weekly Reflection Report for the user's sleep routine.

        Context Data:
        - Total Completed Days (Last 7): {completed_count_week}/7
        - Consistency Level: {consistency_level}
        - Current Routine Tasks: {', '.join([t['text'] for t in data['user_routine_tasks']])}
        - Daily Completion Status (Past 6 days, excluding today):
          {weekly_data_for_llm}

        Report Structure Rules (MUST follow):
        1. **Summary:** Start with a brief paragraph summarizing their overall performance ({completed_count_week} days completed) and identifying their main success or challenge area.
        2. **Reflection & Insight:** Dedicate a paragraph to analyzing the trend. If consistency is 'Needs Improvement', suggest *why* the routine might be difficult (e.g., too many steps, late start time) and suggest one area of the existing routine to simplify. If consistency is 'Excellent', praise the habit strength and suggest a small, new enhancement to the routine (e.g., 'Try adding a 5-minute meditation').
        3. **Actionable Next Step:** Conclude with one clear, forward-looking recommendation for the next 7 days.
        """
        st.session_state.latest_prompt = report_prompt

        llm_non_structured = ChatGoogleGenerativeAI(**llm_config)

        try:
            with st.spinner("Compiling structured report..."):
                report = llm_non_structured.invoke(report_prompt).content
            st.success("Report Generated:")
            st.markdown(report)
        except Exception as e:
            st.error(f"LLM Error generating report: {e}")

st.divider()

# Debug mode
if st.checkbox("Show stored JSON data (Debug)"):
    st.json(data)
