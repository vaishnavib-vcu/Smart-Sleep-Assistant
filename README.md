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

# **Iteration 1 Progress Report**

| User Story ID | Description                                                                                                                   | Assigned To | Status    |
| ------------- | ----------------------------------------------------------------------------------------------------------------------------- | ----------- | --------- |
| #1            | As a user, I want the mentor to decompose my high-level goal into smaller actionable subtasks so I can plan achievable steps. | Teammate 1  | Completed |
| #2            | As a user, I want to track the completion of my subtasks so that I can monitor my progress.                                   | Teammate 2  | Completed |
| #3            | As a user, I want the mentor to generate goal-specific recommendations based on my progress.                                  | Teammate 3  | Completed |

# **Features Implemented**

Streamlit Interface: Interactive UI for goal input and subtask tracking.

LangGraph + Gemini Integration: Decomposes user goals into subtasks using Gemini 2.5 Flash model.

Task Tracking: Users can mark subtasks as completed, with progress automatically updated.

Environment Configuration: .env file for secure API key handling.

Test Cases: Created and uploaded as test_cases_app2.txt (plain text format).

#**Testing Summary**

Verified input/output for multiple goal types (health, productivity, learning).

Tested subtask generation count (max_subtasks_input).

Validated that completed tasks persist in Streamlit session state.

Ensured error handling for missing API key and empty goal input.

| User Story | Description                        | Reason for Deferment                     |
| ---------- | ---------------------------------- | ---------------------------------------- |
| #4         | Motivational feedback generation   | Deferred to Iteration 2 (enhancement)    |
| #5         | Progress visualization with charts | Deferred to Iteration 2 (UI improvement) |
| #10        | Implement save and load 
                functionality for user progress   | Deferred to Iteration 2                  |

#**Team Coordination & Challenges**
Conducted virtual stand-up meetings twice a week.

Used GitHub issues and milestones (FirstIteration) for user story tracking.

**Main challenges:**

Synchronizing commits from multiple teammates.

Managing .env and API key visibility across machines.

Integrating LangGraph reasoning with Gemini model responses.

#**Summary**

Iteration 1 successfully delivered a working prototype of the AI Goal Mentor application.
The mentor can generate subtasks, track user progress, and respond interactively within Streamlit.
Iteration 2 will focus on motivation features, visual analytics, and robust testing.

