# 🌙 Smart Sleep Assistant - Second Iteration Submission

**Course: CMSC 691**
**Project: AI Goal Mentor (A personalized system for building and maintaining sleep habits)**
**Iteration Due Date: December 1st, 2025**

**Group Members:** Vaishnavi Badvane, Sirisha Mandha, Siddartha Kokkula

# 1. Project Overview and Iteration 2 Summary

This project continues the development of a Smart Sleep AI mentor focusing on improving user sleep habits. The Second Iteration concentrated on improving the overall user experience, addressing reasoning robustness (handling vague input), and enhancing system predictability through better interaction design and transparency.

**Key Changes Implemented in Iteration 2:**

| Feature | Design Focus |
| :---: | :---:|
| Vague Goal Handling | The LLM now assesses the user's goal for actionability and provides constructive feedback for refinement if the goal is too general. |
| Trust and Predictability Cues | Added visual indicators for AI Confidence and a persistent Mentor Autonomy setting. |
| Explainability View | Implemented a toggleable view that shows the exact LLM prompt and the structured JSON response, making the planning process transparent. |
| Mentor Autonomy Control | Added a "Mentor Mode" switch (Passive vs. Directive) that influences the tone and firmness of the feedback |
| Routine Management | Added a "Clear Routine" button to allow users to easily discard all existing tasks and start fresh, improving task autonomy. |


# 2. Trust, Predictability, and Autonomy Boundaries 

The core focus of Iteration 2 was to move the mentor from a black-box suggestion tool to a transparent, controllable assistant. We specifically targeted the three pillars of complex AI systems:

**Trust and Predictability by Design**

To build trust, we prioritized making the system's "thinking" visible. The new Explainability View shows the user exactly what contextual data (their bedtime, existing tasks, etc.) was sent to the LLM and the exact structured output it returned. This reduces uncertainty about why the AI generated a specific list. The Confidence Indicator also directly manages expectations: a "Low" confidence rating primes the user to scrutinize the output, preventing an unpredictable failure from eroding trust. We added consistency alerts (US 7) that are displayed prominently, making the system's assessment of user behavior highly predictable.

**Autonomy Boundaries**

We introduced the Mentor Autonomy control (Passive vs. Directive) to allow the user to define the boundary of the agent's influence.

* **Directive Mode:** The mentor operates with high autonomy, providing firm, clear instructions when consistency is low ("You must simplify your routine"). This is suitable for users who want strong external pressure.

* **Passive Mode:** The mentor defers autonomy to the user, framing suggestions as choices ("Would you like to try simplifying your routine?"). This is suitable for users who prefer to maintain control over their routine adjustments.

This switch shifts the locus of control: the user chooses how they are mentored, thereby setting the acceptable boundary for the agent's persuasive behavior. Furthermore, the robust Task Editing (US 2) and Clear Routine features reinforce user autonomy by ensuring that the AI's suggestions are always just that—suggestions—which the user has the final authority to reject, modify, or accept.

# 3. Think-Aloud Evaluation Key Insights

A formative think-aloud evaluation was conducted with two non-team participants to gather initial feedback on trust, predictability, and interaction design.

**Positive Quotes (What Users Found Effective or Clear)**


1. I like how it shows the confidence score—it makes the system feel more transparent.

2. This 'Clear Routine' button is great. If I mess up the generation, I don't have to delete tasks one by one.

3. The planning steps make sense and look easy to follow.


**Negative Quotes (Revealing Confusion, Mistrust, or Unpredictability)**

1. Sometimes the instructions feel generic.

2. When I type a vague goal, the error message flashes but I don't see the text box clearing. I feel like I have to manually erase it and try again.

3. I'm still not sure where the AI knows my bedtime from. Is it saved? I wish it was displayed right next to the goal input.


# 4. Planned Improvements Based on Feedback

* Improve personalization by adding follow-up questions for vague goals and ensuring subtasks reflect user-specific schedule data.

* Enhance input validation so that vague-goal errors persist longer and the goal field visually highlights or clears to show required action.

* Make bedtime/wake-up settings more visible by displaying them next to the main goal input and adding a “Last saved” label for predictability.

* Expand confidence transparency by adding a small tooltip explaining how the score is calculated and allowing users to click it for reasoning details.

* Add an undo option to the “Clear Routine” button and include a confirmation dialog to avoid accidental clearing.

* Improve the planning UI with step indicators and small icons for task types to reinforce clarity and ease of understanding.

# 5. Collaboration and Code Integration Notes
For this iteration, our team worked collaboratively within a single application file instead of using multiple pull requests. All members contributed through shared coding sessions and meaningful commits.

Team Member 2 and Team Member 3’s features—such as UI enhancements, planning logic updates, confidence display, and explainability view—were integrated directly into the main codebase.

This approach allowed us to:

* Avoid merge conflicts

* Iterate faster

* Maintain consistent logic across the single Streamlit interface

* Commit history reflects shared contributions from all team members.


# 6. Repository Structure (Iteration 2)
/SmartSleepAI.py                     <pre> Main Streamlit app with iteration 2 logic </pre> <br>
/docs/transcripts/                   <pre> Think-aloud transcripts (2 participants) <br> </pre>
README.md                            <pre> Revised documentation <br> </pre>
/issues/                             <pre> User stories <br> </pre>

# 7. How to Run the App
pip install -r requirements.txt
streamlit run app.py
