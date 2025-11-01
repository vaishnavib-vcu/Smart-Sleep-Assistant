import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv
import os
import json
import datetime
import pandas as pd
from datetime import timedelta
import random

# ----------------------------
# Load Gemini API Key
# ----------------------------
load_dotenv()
GOOGLE_KEY = os.getenv("GOOGLE_KEY")
genai.configure(api_key=GOOGLE_KEY)

# ----------------------------
# Streamlit App Setup
# ----------------------------
st.set_page_config(page_title="AI Sleep Mentor Dashboard", page_icon="😴", layout="centered")
st.title("😴 AI Goal Mentor – Sleep Better Dashboard")

# ----------------------------
# Data Load/Save Functions
# ----------------------------
def load_data():
    try:
        with open("sleep_data.json", "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"bedtime": "23:00", "wake_time": "07:00", "progress": {}}

def save_data(data):
    with open("sleep_data.json", "w") as f:
        json.dump(data, f, indent=4)

data = load_data()

# ----------------------------
# Bedtime Settings & Reminder
# ----------------------------
st.header("🔔 Bedtime Reminder Settings")
col1, col2 = st.columns(2)
with col1:
    bedtime = st.time_input("Set Bedtime", datetime.datetime.strptime(data["bedtime"], "%H:%M").time())
with col2:
    wake_time = st.time_input("Set Wake-up Time", datetime.datetime.strptime(data["wake_time"], "%H:%M").time())

if st.button("💾 Save Schedule"):
    data["bedtime"] = bedtime.strftime("%H:%M")
    data["wake_time"] = wake_time.strftime("%H:%M")
    save_data(data)
    st.success("Your sleep schedule has been saved!")

# Reminder
current_time = datetime.datetime.now().strftime("%H:%M")
bedtime_obj = datetime.datetime.strptime(data["bedtime"], "%H:%M")
current_obj = datetime.datetime.strptime(current_time, "%H:%M")
delta = (bedtime_obj - current_obj).total_seconds() / 60
if 0 < delta <= 30:
    st.info(f"🌙 Reminder: Only {int(delta)} minutes left before bedtime!")
elif delta <= 0:
    st.warning(f"⏰ It's past your bedtime ({data['bedtime']})!")

st.divider()

# ----------------------------
# Sleep Progress Tracker
# ----------------------------
st.header("📊 Sleep Progress Tracker")
today = datetime.date.today()
progress = data.get("progress", {})

if not progress:
    for i in range(7):
        day = str(today - timedelta(days=i))
        progress[day] = random.randint(40, 100)
    data["progress"] = progress
    save_data(data)

df = pd.DataFrame(list(progress.items()), columns=["Date", "Completion (%)"]).sort_values("Date")
st.line_chart(df.set_index("Date"))

avg_completion = df["Completion (%)"].mean()
missed_days = len(df[df["Completion (%)"] < 50])
st.metric("🌙 Weekly Average", f"{avg_completion:.1f}%")
st.metric("❌ Missed Days", missed_days)

st.divider()

# ----------------------------
# AI Mentor Feedback (Gemini)
# ----------------------------
st.header("💡 Mentor Feedback")

def generate_ai_feedback(avg_completion, missed_days):
    prompt = f"""
    You are an AI sleep mentor. The user's weekly sleep consistency average is {avg_completion:.1f}%.
    They missed {missed_days} nights this week.
    Write a short motivational message (2–3 sentences) that is friendly and encouraging.
    """
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(prompt)
    return response.text

if st.button("🧠 Generate AI Feedback"):
    with st.spinner("Generating feedback..."):
        feedback = generate_ai_feedback(avg_completion, missed_days)
        st.success(feedback)