import streamlit as st
import json
import uuid
from typing import TypedDict, List, Dict, Any, Literal
import time # Used for mocking generation delay

# --- 0. LANGGRAPH/STATE IMPORTS (Teammate 3 - Foundation) ---

# Mock classes required for LangGraph execution
class GraphNode:
    def __init__(self, func):
        self.func = func
    def __call__(self, state):
        return self.func(state)

class StateGraph:
    def __init__(self, state_schema):
        self.nodes = {}
        self.edges = {}
        self.schema = state_schema
        self.start_node = None
    def add_node(self, name: str, node_func):
        self.nodes[name] = GraphNode(node_func)
    def set_entry_point(self, name: str):
        self.start_node = name
    def add_edge(self, start: str, end: str):
        self.edges[start] = end
    def add_conditional_edges(self, start: str, condition_func, mapping: Dict[str, str]):
        self.edges[start] = {"func": condition_func, "mapping": mapping}
    def invoke(self, state, config=None):
        current_node_name = self.start_node
        current_state = dict(state)
        while current_node_name in self.nodes:
            node = self.nodes[current_node_name]
            # Execute node logic and update the state
            new_state_updates = node(current_state)
            current_state.update(new_state_updates)

            # Reset user input after processing
            current_state["user_input"] = ""

            next_logic = self.edges.get(current_node_name)
            if isinstance(next_logic, dict) and "func" in next_logic:
                condition_result = next_logic["func"](current_state)
                current_node_name = next_logic["mapping"].get(condition_result, None)
            elif isinstance(next_logic, str):
                current_node_name = next_logic
            else:
                current_node_name = None
            if current_node_name is None or current_node_name == "END":
                break
        return current_state

# --- STATE DEFINITION (Teammate 3 - US10 Persistence/State) ---
class TaskItem(TypedDict):
    task_id: int
    description: str
    duration: str # Added from user's new UI
    priority: str # Added from user's new UI
    status: Literal["pending", "complete", "modified", "removed"]
    is_active: bool

class RoutineState(TypedDict):
    """The complete state of the sleep mentor application."""
    user_goal: str
    max_subtasks: int # Added from user's new UI
    current_routine: List[TaskItem]
    routine_status: Literal["planning", "awaiting_confirmation", "active", "completed"]
    progress_status: str
    user_input: str # Command string from user

# Mock environment variables (Teammate 3 - US10 Persistence/State)
if 'firebaseConfig' not in st.session_state: st.session_state.firebaseConfig = {}
if 'appId' not in st.session_state: st.session_state.appId = 'sleep-mentor-app-' + str(uuid.uuid4())
firebaseConfig = st.session_state.firebaseConfig
appId = st.session_state.appId

# --- 1. MOCK LLM API FUNCTION (US1 Logic) ---
def call_gemini_decompose(goal: str, max_tasks: int) -> List[Dict[str, str]]:
    """Mocks the LLM call to Gemini API to decompose a high-level goal."""
    st.toast("Generating routine steps using Gemini...")
    time.sleep(1) # Mock LLM latency

    # Static list, now used as the source for the mock decomposition
    all_sample_tasks = [
        {"task": "Set a fixed bedtime (10:30 PM) and wake-up time (7:00 AM) - US3 data point", "duration": "0 min", "priority": "High"},
        {"task": "Create a relaxing pre-sleep routine (reading, meditation)", "duration": "15 min", "priority": "High"},
        {"task": "Optimize bedroom environment (dark, quiet, cool)", "duration": "20 min", "priority": "Medium"},
        {"task": "Limit screen time before bed", "duration": "10 min", "priority": "High"},
        {"task": "Avoid caffeine and alcohol intake after 4 PM", "duration": "5 min", "priority": "Medium"},
        {"task": "Incorporate relaxation techniques (deep breathing, meditation)", "duration": "10 min", "priority": "Medium"},
    ]

    return all_sample_tasks[:max_tasks]


# --- 2. LANGGRAPH NODES ---

# --- NODE 1: Goal Decomposition (Teammate 1 - US1 Logic) ---
def decompose_goal(state: RoutineState) -> RoutineState:
    """Uses the LLM to convert a high-level goal into actionable tasks (US1)."""
    goal = state["user_goal"]
    max_tasks = state["max_subtasks"]

    if not goal:
        return {"progress_status": "Please enter a high-level sleep goal."}

    st.session_state.is_generating = True

    # Call the mocked LLM function using the new max_tasks parameter
    task_descriptions = call_gemini_decompose(goal, max_tasks)

    # Convert descriptions into structured TaskItems
    new_routine = []
    for i, t_data in enumerate(task_descriptions):
        # Only set the first task as active for the checklist flow (US4)
        is_active = (i == 0)
        new_routine.append({
            "task_id": i + 1,
            "description": t_data['task'],
            "duration": t_data['duration'],
            "priority": t_data['priority'],
            "status": "pending",
            "is_active": is_active
        })

    st.session_state.is_generating = False

    return {
        "current_routine": new_routine,
        "routine_status": "awaiting_confirmation",
        "progress_status": "Initial plan generated, awaiting confirmation (US1)."
    }


# --- NODE 2: Process User Action and Update State (Teammate 1 - US2 & US4 Logic) ---
def update_progress(state: RoutineState) -> RoutineState:
    """
    Processes user feedback (complete/modify/remove/confirm) and updates the routine state.
    Handles US2 (Edit/Confirm) and US4 (Checklist).
    """

    user_action = state.get("user_input", "").strip().lower()
    routine = state.get("current_routine", [])

    if not user_action:
        return state

    parts = user_action.split()
    if not parts:
        return {"progress_status": "Action not recognized. Try 'complete 1' or 'modify 1 [new text]'."}

    action = parts[0]

    # Internal command to trigger decomposition (handled by Teammate 3's route_action)
    if action == "generate_plan":
        # The goal/max_subtasks are already updated in run_graph before this node
        return state

    # --- US4: COMPLETE TASK (Checklist Flow) ---
    if action == "complete":
        # Logic is complex; implemented in the UI using checkboxes that update the state directly.
        # This node primarily handles command-line edits/confirms, but we ensure status update consistency.
        return {"progress_status": "Use the checkboxes to complete tasks."}

    # --- US2: CONFIRM PLAN ---
    elif action == "confirm_plan":
        # US2: Transition from 'awaiting_confirmation' to 'active'
        return {"routine_status": "active", "progress_status": "Routine started. Good luck! (US2)"}

    # --- US2: MODIFY TASK ---
    elif action == "modify":
        # Format: modify [task_id] [new description]
        try:
            task_id_to_modify = int(parts[1])
            new_description = " ".join(parts[2:])

            if not new_description:
                 return {"progress_status": "Missing new description for 'modify'. E.g., 'modify 3 Read for 20 minutes'."}

            for i, task in enumerate(routine):
                if task["task_id"] == task_id_to_modify:
                    # NOTE: We only update the description here, not duration/priority for simplicity
                    routine[i]["description"] = new_description
                    routine[i]["status"] = "modified"

                    return {
                        "current_routine": routine,
                        "progress_status": f"Task {task_id_to_modify} modified. Routine saved. (US2)"
                    }

            return {"progress_status": f"Task {task_id_to_modify} not found."}

        except (IndexError, ValueError):
            return {"progress_status": "Invalid 'modify' command. Use 'modify [task_id] [new description]'."}

    # --- US2: REMOVE TASK ---
    elif action == "remove":
        # Format: remove [task_id]
        try:
            task_id_to_remove = int(parts[1])
            initial_count = len(routine)

            # Filter out the task and re-index
            new_routine = [t for t in routine if t["task_id"] != task_id_to_remove]

            if len(new_routine) < initial_count:
                # Re-index remaining tasks to maintain sequential IDs (US2)
                for i, task in enumerate(new_routine):
                    task["task_id"] = i + 1
                    # Re-establish active status for the first pending task
                    task["is_active"] = (i == 0 and task["status"] == "pending")

                # If the current active task was removed, activate the new first task
                if new_routine and not any(t["is_active"] for t in new_routine):
                    for task in new_routine:
                        if task["status"] == "pending":
                            task["is_active"] = True
                            break

                return {
                    "current_routine": new_routine,
                    "progress_status": f"Task removed and re-indexed. Routine saved. (US2)"
                }
            else:
                return {"progress_status": f"Task {task_id_to_remove} not found."}

        except (IndexError, ValueError):
            return {"progress_status": "Invalid 'remove' command. Use 'remove [task_id]'."}

    # --- NEW: Reset Plan (to allow regeneration) ---
    elif action == "reset_plan":
        return {
            "user_goal": "",
            "current_routine": [],
            "routine_status": "planning",
            "progress_status": "Plan reset. Enter a new High-Level Sleep Goal to begin (US1).",
        }

    # --- UNKNOWN ACTION ---
    return {"progress_status": f"Action '{action}' not recognized"}


# --- 3. LANGGRAPH DEFINITION (Teammate 3 - Foundation) ---

# 3.1 Define the State Machine and Nodes
app_graph = StateGraph(RoutineState)
app_graph.add_node("decompose_goal", decompose_goal)
app_graph.add_node("update_progress", update_progress)
app_graph.set_entry_point("update_progress") # Always start by processing the user input

# 3.2 Define the Conditional Edges
def route_action(state: RoutineState) -> str:
    """Routes based on the user_input command."""
    user_input = state.get("user_input", "").strip().lower()

    if user_input.startswith("generate_plan"):
        return "decompose" # Go to AI decomposition (US1)

    # Added reset_plan to the routing logic
    elif user_input.startswith(("confirm_plan", "modify", "remove", "reset_plan")):
        return "update" # Process the user action (US2 / Reset)

    return "no_op" # Default path (used for simple state updates like checkbox clicks)

app_graph.add_conditional_edges(
    "update_progress",
    route_action,
    {
        "decompose": "decompose_goal",
        "update": "update_progress",
        "no_op": "END"
    }
)

app_graph.add_edge("decompose_goal", "update_progress")


# --- 4. STREAMLIT APP UI & LOGIC (Teammate 1 - US1, US2, US4 UI) ---

def init_state():
    """Initializes session state for US10 persistence."""
    if "langgraph_state" not in st.session_state:
        st.session_state.langgraph_state: RoutineState = {
            "user_goal": "",
            "max_subtasks": 3,
            "current_routine": [],
            "routine_status": "planning",
            "progress_status": "Enter your High-Level Sleep Goal to begin (US1).",
            "user_input": ""
        }
    if "is_generating" not in st.session_state:
        st.session_state.is_generating = False

init_state()

# --- Core Logic to Run LangGraph ---
def run_graph(command: str, goal: str = None, max_subtasks: int = None):
    """Updates state with a command and invokes the LangGraph."""
    state = st.session_state.langgraph_state

    # NEW: Handle goal/max_subtasks update if passed directly via button's on_click
    if command == "generate_plan" and goal is not None and max_subtasks is not None:
        state["user_goal"] = goal
        state["max_subtasks"] = max_subtasks

    state["user_input"] = command
    new_state = app_graph.invoke(state, config={"recursion_limit": 100})
    st.session_state.langgraph_state.update(new_state)
    # The graph is now set up to handle the command and re-render will reflect the changes
    st.rerun()

# --- Task Completion/Uncompletion Handler (US4 Sequential Logic) ---
def update_task_status(task_id: int, is_checked: bool):
    """
    Handles the US4 sequential checklist flow when a checkbox is clicked.
    This callback no longer calls st.rerun() or run_graph to avoid the no-op error.
    It relies on Streamlit's implicit rerun to process state changes.
    """
    state = st.session_state.langgraph_state

    for i, task in enumerate(state["current_routine"]):
        if task["task_id"] == task_id:

            if is_checked:
                # --- Attempting to COMPLETE ---
                if task["status"] == "pending" and task["is_active"]:
                    # LEGAL: Update state for completion and activate next task
                    state["current_routine"][i]["status"] = "complete"
                    state["current_routine"][i]["is_active"] = False

                    # Activate the next pending task
                    for j in range(i + 1, len(state["current_routine"])):
                        if state["current_routine"][j]["status"] == "pending":
                            state["current_routine"][j]["is_active"] = True
                            break
                    # Continue to update routine status check below...

                elif task["status"] == "complete":
                    # Already complete, no change needed.
                    return

                else:
                    # ILLEGAL: Not the active task
                    st.toast(f"Task {task_id} is not the active task (➡️). Complete tasks in sequence.")

                    # CRITICAL FIX: Force the checkbox value in Streamlit's session state
                    # back to its current internal, unmodified state (which is False for a pending task).
                    # This corrects the widget's value for the re-render when the implicit rerun happens.
                    st.session_state[f"task_check_{task_id}"] = False

                    return # Exit early without modifying internal state or calling run_graph

            # --- Attempting to UN-COMPLETE (unchecked) ---
            else:
                if task["status"] == "complete":
                    # LEGAL: Revert state
                    state["current_routine"][i]["status"] = "pending"
                    # Deactivate subsequent active tasks and make THIS task active
                    for j in range(i + 1, len(state["current_routine"])):
                        state["current_routine"][j]["is_active"] = False
                    state["current_routine"][i]["is_active"] = True
                    # Continue to update routine status check below...

                else:
                    # Not a completed task, ignore uncheck attempt
                    return

    # --- Update Routine Status (Only reached if a legal completion/uncompletion occurred) ---
    completed_count = sum(1 for t in state["current_routine"] if t["status"] == "complete")
    total_count = len(state["current_routine"])

    if completed_count == total_count and total_count > 0:
        state["routine_status"] = "completed"
        state["progress_status"] = "Routine COMPLETE! Fantastic consistency tonight. (US4)"
    elif state["routine_status"] == "completed" and completed_count < total_count:
        state["routine_status"] = "active"
        state["progress_status"] = "Resumed routine tracking."

    st.session_state.langgraph_state.update(state)
    # The callback finishes, and Streamlit's standard implicit rerun will now process the updated state.

# --- UI Rendering Function ---
def render_app():
    state = st.session_state.langgraph_state

    st.title("🌙 AI Goal Mentor — Iteration 1")
    st.write("Decompose a high-level goal into actionable subtasks and track your progress.")

    # --- US1 Input Fields ---
    with st.container():
        st.markdown("##### 🎯 Define Your Goal (US1)")

        # Modified columns to include the new Reset button
        col1, col2, col3 = st.columns([3, 1, 1])

        with col1:
            goal_input = st.text_input(
                "Enter your high-level goal:",
                key="goal_input_key",
                value=state["user_goal"],
                disabled=state["routine_status"] != "planning"
            )
        with col2:
            max_subtasks_input = st.number_input(
                "Max subtasks:",
                min_value=1, max_value=10, value=state["max_subtasks"], step=1,
                key="max_subtasks_key",
                disabled=state["routine_status"] != "planning",
                help="The maximum number of steps the mentor will generate."
            )

        with col3:
            # New Reset/Regenerate button
            if state["routine_status"] != "planning":
                st.button(
                    "🔄 Reset/New Plan",
                    key="reset_plan_button", # Added key for explicit ID
                    help="Clear the current plan and start over.",
                    on_click=run_graph,
                    args=("reset_plan",)
                )

            # Original Generate Plan button, only shown if status is 'planning'
            elif state["routine_status"] == "planning":
                # Changed to use on_click and pass arguments directly for robustness
                st.button(
                    "Generate Plan",
                    key="generate_plan_button",
                    disabled=st.session_state.is_generating or not goal_input, # Disabled if generating or goal is empty
                    on_click=run_graph,
                    args=("generate_plan", goal_input, max_subtasks_input)
                )

    # --- STATUS BAR ---
    st.divider()
    st.info(f"**Status:** {state['routine_status'].replace('_', ' ').title()} | **Feedback:** {state['progress_status']}")
    st.divider()

    # --- US4/US2 Routine Display ---
    if state["current_routine"]:
        st.subheader("🧭 Your Personalized Night Routine Plan:")

        # --- US2: Confirmation Button (Awaiting Confirmation State) ---
        if state["routine_status"] == "awaiting_confirmation":
            if st.button("✅ Confirm Routine and Start Tracking (US2)", help="Confirm this plan to activate the checklist."):
                run_graph("confirm_plan")
            st.caption("Review the plan below. If you need to change it, use the Edit/Remove commands.")

        # --- US4: Task List ---
        completed_count = sum(1 for t in state["current_routine"] if t["status"] == "complete")
        total_tasks = len(state["current_routine"])
        progress_bar_value = completed_count / max(1, total_tasks)
        st.progress(progress_bar_value, text=f"Progress: {completed_count}/{total_tasks} tasks completed ✅")

        # Display tasks with sequential checklist logic
        for i, t in enumerate(state["current_routine"]):
            is_disabled = t["status"] != "complete" and not t["is_active"]
            is_checked = t["status"] == "complete"

            col_check, col_desc, col_edit, col_remove = st.columns([0.1, 3.5, 0.4, 0.4])

            # Apply sequential styling
            if t["is_active"]:
                 status_icon = "➡️"
                 status_style = "background-color: #FFFBEB; border-left: 5px solid #F59E0B; padding: 10px; border-radius: 5px;"
            elif t["status"] == "complete":
                 status_icon = "✅"
                 status_style = "background-color: #D1FAE5; border-left: 5px solid #10B981; padding: 10px; border-radius: 5px;"
            else:
                 status_icon = "⏳"
                 status_style = "background-color: #F3F4F6; border-left: 5px solid #9CA3AF; padding: 10px; border-radius: 5px;"

            # Checkbox and Description
            with col_check:
                if state["routine_status"] == "active" or t["status"] == "complete":
                    st.checkbox(
                        "",
                        key=f"task_check_{t['task_id']}",
                        value=is_checked,
                        disabled=is_disabled,
                        on_change=update_task_status,
                        args=(t['task_id'], not is_checked)
                    )

            with col_desc:
                st.markdown(
                    f"<div style='{status_style}'>"
                    f"**{t['task_id']}** {status_icon} **{t['description']}** <span style='float: right; color: #6B7280; font-size: 0.9em;'>{t['duration']} / {t['priority']}</span>"
                    "</div>",
                    unsafe_allow_html=True
                )

            # --- US2: Edit/Remove Buttons ---
            if state["routine_status"] == "awaiting_confirmation":
                with col_edit:
                    if st.button("✏️", key=f"edit_{t['task_id']}", help=f"Edit Task {t['task_id']}"):
                        st.session_state[f'edit_task_id'] = t['task_id']
                        st.session_state[f'edit_task_desc'] = t['description']
                        st.rerun()

                with col_remove:
                    if st.button("🗑️", key=f"remove_{t['task_id']}", help=f"Remove Task {t['task_id']}"):
                        run_graph(f"remove {t['task_id']}")

        # --- US2: Floating Edit Modal (for simplicity, using a hidden container) ---
        if 'edit_task_id' in st.session_state and st.session_state['edit_task_id'] is not None:
            task_id = st.session_state['edit_task_id']
            st.markdown("### ✏️ Edit Task")

            new_desc = st.text_input("New Task Description:", value=st.session_state['edit_task_desc'], key="edit_desc_input")

            col_save, col_cancel = st.columns(2)
            with col_save:
                if st.button("Save Changes"):
                    run_graph(f"modify {task_id} {new_desc}")
                    st.session_state['edit_task_id'] = None
            with col_cancel:
                if st.button("Cancel"):
                    st.session_state['edit_task_id'] = None
                    st.rerun()


# 4.3 Run the application
if __name__ == "__main__":
    render_app()
    st.divider()
    st.markdown(f"**App ID:** `{appId}` (For US10 Persistence Mock)")
