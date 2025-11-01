# project-smartsquad
# [CMSC 691] AI Goal Mentor: Sleep Routine Domain

**Project Overview**

AI Goal Mentor is an intelligent assistant that helps users achieve personal development goals through decomposition, progress tracking and adaptive feedback.

For this iteration, our focus domain is **Sleep Health** -- helping users **"Sleep better and establish a consistent night routine"**

The mentor uses **LangGraph** for reasoning (goal decomposition and plan generation) and **Streamlit** for an interactive UI. It breaks abstract goals into small, actionable tasks and lets the user confirm, modify and mark them complete.

# **Technical Stack**

**LangGraph** -- It is responsible for defining the state, managing the conversational flow, goal decomposition logic, and dynamic task replanning based on user progress.

**Streamlit** -- The user interface framework, providing clean, interactive web application for user input.

**Python** -- Used for developing the code

**LLM** -- Gemini 2.5 Flash is used for this project.

## Iteration 1 Update

### Completed User Stories
- User Story 1: Enter a high-level goal → system generates actionable subtasks ✅
- User Story 2: View personalized night routine plan ✅
- User Story 4: Mark tasks as complete to track progress ✅

*(Remaining user stories deferred to Iteration 2)*

### App Features Implemented
- Input for high-level goals.
- Dynamic generation of a specified number of subtasks with duration and priority.
- Task completion tracker updates progress.
- Streamlit interface for interactive use.

### How to Run
1. Ensure `.env` file contains `GOOGLE_API_KEY`.
2. Install dependencies: `pip install -r requirements.txt`
3. Run the app: `streamlit run app2.py`

### Technical Notes
- Successfully integrated LangGraph + Gemini LLM for dynamic task generation.
- Encountered API authentication setup issues (resolved via `.env`).
- Prototype demonstrates working goal decomposition and task tracking.

### Conclusion
Iteration 1 meets project requirements and demonstrates a working prototype with implemented user stories 1, 2, and 4.


# **Iteration 1 Progress Report**

This section will be filled out before the November 1st, 2025 submission deadline.
