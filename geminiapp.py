import streamlit as st
import json
import uuid
from typing import TypedDict, List, Dict, Any, Literal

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
            new_state_updates = node(current_state)
            current_state.update(new_state_updates)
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
    status: Literal["pending", "complete", "modified", "removed"]
    is_active: bool

class RoutineState(TypedDict):
    """The complete state of the sleep mentor application."""
    user_goal: str
    current_routine: List[TaskItem]
    routine_status: Literal["planning", "awaiting_confirmation", "active", "completed"]
    progress_status: str
    user_input: str

# Mock environment variables (Teammate 3 - US10 Persistence/State)
if 'firebaseConfig' not in st.session_state: st.session_state.firebaseConfig = {}
if 'appId' not in st.session_state: st.session_state.appId = 'sleep-mentor-app-' + str(uuid.uuid4())
if 'initialAuthToken' not in st.session_state: st.session_state.initialAuthToken = 'mock-auth-token-12345'
firebaseConfig = st.session_state.firebaseConfig
appId = st.session_state.appId
initialAuthToken = st.session_state.initialAuthToken

# --- 1. LLM API FUNCTION (Teammate 1 - US1 Logic) ---
def call_gemini_decompose(goal: str) -> List[str]:
    """Mocks the LLM call to Gemini API to decompose a high-level goal."""
    goal_lower = goal.lower()

    # Specific mocked responses based on common user goals
    if "bedtime" in goal_lower:
        tasks = [
            "Start dimming lights and winding down 30 minutes before sleep",
            "Turn off all electronic screens 15 minutes before bed",
            "Read 15 minutes of a physical book in low light",
            "Perform 5 minutes of mindful breathing or light stretching",
            "Be in bed by the target time ready for sleep"
        ]
    elif "sleep better" in goal_lower or "improve sleep" in goal_lower:
        tasks = [
            "Maintain consistent wake-up and bedtime, even on weekends",
            "Avoid caffeine and heavy meals 3 hours before bed",
            "Ensure the bedroom is dark, quiet, and cool (around 68°F)",
            "Limit screen exposure in the hour leading up to sleep",
            "Get at least 30 minutes of natural daylight exposure daily"
        ]
    else:
        # Generic plan for other goals
        tasks = [
            f"Define a fixed routine time based on the goal: '{goal}'",
            "Complete a relaxing pre-sleep ritual (e.g., hot shower, reading)",
            "Ensure the sleep environment is optimized (dark, quiet, cool)",
            "Avoid heavy exercise or stimulating activities late in the evening",
            "Track daily sleep metrics for feedback"
        ]

    return tasks


# --- 2. LANGGRAPH NODES ---

# --- NODE 1: Goal Decomposition (Teammate 1 - US1 Logic) ---
def decompose_goal(state: RoutineState) -> RoutineState:
    """Uses the LLM to convert a high-level goal into actionable tasks (US1)."""
    goal = state["user_goal"]

    if not goal:
        return {"progress_status": "Please enter a high-level sleep goal."}

    st.session_state.is_generating = True
    st.toast("Generating routine steps using Gemini...")

    # Call the mocked LLM function
    task_descriptions = call_gemini_decompose(goal)

    # Convert descriptions into structured TaskItems
    new_routine = []
    for i, desc in enumerate(task_descriptions):
        # Only set the first task as active for the checklist flow (US4)
        is_active = (i == 0)
        new_routine.append({
            "task_id": i + 1,
            "description": desc,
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
        return state

    # --- US4: COMPLETE TASK (Checklist Flow) ---
    if action == "complete":
        try:
            task_id_to_complete = int(parts[1])
            found = False

            for i, task in enumerate(routine):
                if task["task_id"] == task_id_to_complete and task["status"] == "pending":
                    routine[i]["status"] = "complete"
                    routine[i]["is_active"] = False
                    found = True

                    # Find and activate the next pending task (US4: Core Checklist Flow Logic)
                    next_active_id = None
                    for j in range(i + 1, len(routine)):
                        if routine[j]["status"] == "pending":
                            routine[j]["is_active"] = True
                            next_active_id = routine[j]["task_id"]
                            break

                    completed_count = sum(1 for t in routine if t["status"] == "complete")
                    total_count = len(routine)

                    if completed_count == total_count:
                         new_status = "completed"
                         progress_msg = "Routine COMPLETE! Fantastic consistency tonight. (US4)"
                    else:
                         new_status = state["routine_status"]
                         progress_msg = f"Task {task_id_to_complete} marked complete. {completed_count}/{total_count} tasks done. (US4)"

                    return {
                        "current_routine": routine,
                        "routine_status": new_status,
                        "progress_status": progress_msg,
                        "next_action_id": next_active_id
                    }

            if not found:
                 return {"progress_status": f"Task {task_id_to_complete} is not pending or does not exist."}

        except (IndexError, ValueError):
            return {"progress_status": "Invalid 'complete' command. Use 'complete [task_id]'."}

    # --- US2: MODIFY TASK ---
    elif action == "modify":
        try:
            task_id_to_modify = int(parts[1])
            new_description = " ".join(parts[2:]) # Everything after the ID is the new description

            if not new_description:
                 return {"progress_status": "Missing new description for 'modify'. E.g., 'modify 3 read for 20 minutes'."}

            for i, task in enumerate(routine):
                if task["task_id"] == task_id_to_modify:
                    routine[i]["description"] = new_description
                    routine[i]["status"] = "modified" # Mark as modified

                    return {
                        "current_routine": routine,
                        "progress_status": f"Task {task_id_to_modify} modified. Routine saved. (US2)"
                    }

            return {"progress_status": f"Task {task_id_to_modify} not found."}

        except (IndexError, ValueError):
            return {"progress_status": "Invalid 'modify' command. Use 'modify [task_id] [new description]'."}

    # --- US2: REMOVE TASK ---
    elif action == "remove":
        try:
            task_id_to_remove = int(parts[1])
            initial_count = len(routine)

            # Filter out the task to remove it
            new_routine = [t for t in routine if t["task_id"] != task_id_to_remove]

            if len(new_routine) < initial_count:
                # Re-index remaining tasks to maintain sequential IDs (US2)
                for i, task in enumerate(new_routine):
                    new_routine[i]["task_id"] = i + 1

                # Ensure only the new first task is active after re-indexing
                if new_routine:
                    for i, task in enumerate(new_routine):
                        new_routine[i]["is_active"] = (i == 0)

                return {
                    "current_routine": new_routine,
                    "progress_status": f"Task removed. Routine saved. (US2)"
                }
            else:
                return {"progress_status": f"Task {task_id_to_remove} not found."}

        except (IndexError, ValueError):
            return {"progress_status": "Invalid 'remove' command. Use 'remove [task_id]'."}

    # --- US2: CONFIRM PLAN ---
    elif action == "confirm_plan":
        # US2: Transition from 'awaiting_confirmation' to 'active'
        return {"routine_status": "active", "progress_status": "Routine started. Good luck! (US2)"}

    # --- UNKNOWN ACTION ---
    return {"progress_status": f"Action '{action}' not recognized."}


# --- 3. LANGGRAPH DEFINITION (Teammate 3 - Foundation) ---

# 3.1 Define the State Machine and Nodes
app_graph = StateGraph(RoutineState)
app_graph.add_node("decompose_goal", decompose_goal)
app_graph.add_node("update_progress", update_progress)
app_graph.set_entry_point("update_progress") # Always start by processing the user input

# 3.2 Define the Conditional Edges
def route_action(state: RoutineState) -> str:
    """Routes based on the user_goal and routine_status."""
    user_goal = state.get("user_goal", "").strip()
    user_input = state.get("user_input", "").strip().lower()
    routine_status = state.get("routine_status", "planning")

    if user_input.startswith("generate_plan") and user_goal and routine_status == "planning":
        return "decompose" # Go to AI decomposition (US1)

    elif user_input.startswith(("complete", "modify", "remove", "confirm_plan")):
        return "update" # Process the user action (US2, US4)

    return "no_op" # Default path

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

# 4.1 State Initialization (Teammate 3 - US10 Persistence)
def init_state():
    """Initializes session state for US10 persistence."""
    if "langgraph_state" not in st.session_state:
        st.session_state.langgraph_state: RoutineState = {
            "user_goal": "",
            "current_routine": [],
            "routine_status": "planning",
            "progress_status": "Enter your High-Level Sleep Goal to begin (US1).",
            "user_input": ""
        }
    if "is_generating" not in st.session_state:
        st.session_state.is_generating = False

init_state()

st.set_page_config(layout="wide", page_title="AI Sleep Mentor")


# 4.2 UI Rendering Function (Teammate 1 - US1, US2, US4 UI)
def render_app():
    """Renders the entire Streamlit UI based on the current LangGraph state."""
    state = st.session_state.langgraph_state

    st.title("🌙 AI Sleep Mentor: Routine Optimizer")

    # Display Status and Progress
    st.info(f"**Current Status:** {state['routine_status'].replace('_', ' ').title()} | **Feedback:** {state['progress_status']}")

    # --- US1: Goal Input UI (Planning State) ---
    if state["routine_status"] == "planning":
        st.markdown("##### 🎯 Define Your Goal (US1)")
        goal = st.text_input(
            "Enter your High-Level Sleep Goal (e.g., Establish a consistent 10 PM bedtime routine):",
            key="goal_input_key",
            value=state["user_goal"]
        )

        if st.button("Generate Routine Plan (US1)", disabled=st.session_state.is_generating):
            if goal:
                # Set up the state and trigger the graph invocation
                st.session_state.langgraph_state["user_goal"] = goal
                st.session_state.langgraph_state["user_input"] = "generate_plan"

                new_state = app_graph.invoke(st.session_state.langgraph_state, config={"recursion_limit": 100})
                st.session_state.langgraph_state.update(new_state)
                st.rerun()
            else:
                st.error("Goal cannot be empty.")

    # --- US4: Routine Display and Checklist ---
    if state["current_routine"]:
        st.markdown("---")

        st.markdown("##### 📋 Current Night Routine (US4)")

        # US5 Mock: Progress Bar
        completed_tasks = sum(1 for t in state["current_routine"] if t["status"] == "complete")
        total_tasks = len(state["current_routine"])
        progress_bar_value = completed_tasks / max(1, total_tasks)
        st.progress(progress_bar_value, text=f"{int(progress_bar_value * 100)}% Tasks Completed")

        # US4: Task List Rendering
        for task in state["current_routine"]:
            if task["status"] != "removed":
                if task["status"] == "complete":
                    status_icon = "✅"
                    style_class = "text-green-600 line-through"
                elif task["is_active"]:
                    status_icon = "➡️"
                    style_class = "text-yellow-600 font-bold"
                elif task["status"] == "modified":
                    status_icon = "✏️"
                    style_class = "text-blue-500 italic"
                else:
                    status_icon = "⏳"
                    style_class = "text-gray-500"

                st.markdown(
                    f"<div style='padding: 5px; border-left: 5px solid; margin-bottom: 5px; border-radius: 5px; border-color: {'#34D399' if task['status'] == 'complete' else '#F59E0B' if task['is_active'] else '#D1D5DB'};'>"
                    f"{status_icon} **Task {task['task_id']}:** {task['description']}"
                    "</div>",
                    unsafe_allow_html=True
                )

        st.markdown("---")

        # --- US2/US4: Action Inputs and Confirmation UI ---

        if state["routine_status"] == "awaiting_confirmation":
            if st.button("Confirm and Start Routine (US2)", key="confirm_btn"):
                st.session_state.langgraph_state["user_input"] = "confirm_plan"
                new_state = app_graph.invoke(st.session_state.langgraph_state, config={"recursion_limit": 100})
                st.session_state.langgraph_state.update(new_state)
                st.rerun()

        elif state["routine_status"] == "active":
            st.markdown("##### 🛠️ Interact with Routine (US2, US4)")

            action_input = st.text_input(
                "Enter Action Command:",
                placeholder="e.g., complete 1, modify 3 New Description, remove 2",
                key="action_input_key"
            )

            if st.button("Submit Action Command"):
                if action_input:
                    st.session_state.langgraph_state["user_input"] = action_input
                    new_state = app_graph.invoke(st.session_state.langgraph_state, config={"recursion_limit": 100})
                    st.session_state.langgraph_state.update(new_state)
                    st.rerun()
                else:
                    st.error("Please enter a command.")

            st.caption("Use `complete [ID]` to check off a task (US4). Use `modify [ID] [new text]` or `remove [ID]` to change the plan (US2).")

# 4.3 Run the application
if __name__ == "__main__":
    render_app()
    st.divider()
    st.markdown(f"**App ID:** `{appId}` (For US10 Persistence Mock)")
    st.markdown("*(Note: Due to the single-file constraint, Firebase persistence (US10) is mocked using Streamlit's `session_state`.)*")
