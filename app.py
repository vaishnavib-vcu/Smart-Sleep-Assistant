import streamlit as st
import json
from datetime import datetime, timedelta
from langgraph.graph import StateGraph, END

# ------------------ Data Storage -----------------------
DATA_FILE = "sleep_data.json"

default_data = {
    "sleep_tasks": [
        "Turn off screens",
        "Meditate",
        "Read a book",
        "Avoid caffeine"
    ],
    "completed_days": {},
    "motivational_quotes": [
        "Your future self will thank you for this!",
        "Better sleep = better life 😴",
        "Small steps build strong habits 💪"
    ],
    "last_saved": None
}

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return default_data.copy()

def save_data(data):
    data["last_saved"] = datetime.now().strftime("%Y-%m-%d")
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# ---------------- LangGraph State -----------------------
class State(dict):
    data: dict
    daily_status: str
    motivation: str


# --------- LangGraph Nodes ---------

def load_state_node(state: State):
    state["data"] = load_data()
    return state

def check_daily_completion_node(state: State):
    if "data" not in state:
        state["data"] = load_data()

    today = datetime.now().strftime("%Y-%m-%d")
    state["daily_status"] = state["data"]["completed_days"].get(today, "incomplete")
    return state

def motivate_node(state: State):
    if "data" not in state:
        state["data"] = load_data()

    quotes = state["data"].get("motivational_quotes", [])
    state["motivation"] = quotes[0] if quotes else "Let's build a healthy sleep habit! 🌙"
    return state


# Build LangGraph
graph = StateGraph(State)

graph.add_node("load_state", load_state_node)
graph.add_node("check_daily", check_daily_completion_node)
graph.add_node("motivate", motivate_node)

graph.set_entry_point("load_state")
graph.add_edge("load_state", "check_daily")
graph.add_edge("check_daily", "motivate")
graph.add_edge("motivate", END)

app = graph.compile()

# ---------------- Streamlit UI -----------------------
st.title("🌙 AI Sleep Mentor — Habit Tracker")

state = app.invoke({})  # Run graph

data = state["data"]
today = datetime.now().strftime("%Y-%m-%d")

st.subheader("✅ Night Routine Tasks")

completed = st.checkbox("Mark today's sleep routine as completed",
                        value=data["completed_days"].get(today) == "complete")

if completed:
    data["completed_days"][today] = "complete"
    save_data(data)
    st.success("🎉 Great job! You completed your sleep routine today!")

st.write("---")

st.subheader("✨ Motivation for Tonight")
st.info(state["motivation"])

st.write("---")

# Weekly summary
st.subheader("📊 Weekly Reflection")
last_7_days = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7)]
completed_count = sum(1 for d in last_7_days if data["completed_days"].get(d) == "complete")

st.write(f"✅ Days completed this week: **{completed_count} / 7**")
st.progress(completed_count / 7)

st.write("---")

# Debug JSON
if st.checkbox("Show stored sleep data"):
    st.json(data)
