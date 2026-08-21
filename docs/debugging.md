Recommended Layout
Left Debug Panel (Story & Character State)

Top half: Story Progression & Status
Current Main Plot + stage
Active Subplots
Current Scene goal / conflict / outcome
Global flags & world state summary
Recent major events

Bottom half: Character Progression & Status
Protagonist current state (mood, goals, agency level)
Key supporting characters (relationship scores, current goals, secrets known)
Recent relationship changes


Right Debug Panel (AI Memory & Context)

Top half: What is being remembered (Hindsight / Episodic Memory)
Compressed summaries of past scenes
Important facts the system is currently tracking
Unresolved plot threads

Bottom half: What is being sent as context
Exact context window / prompt sections being sent to the model
Character sheets included
Active constraints
Token count (very useful)



Implementation Advice

Make both panels toggleable with a small button (or keyboard shortcut)
Only show them in development / admin mode (hide completely for normal players)
Use a clean, readable dark theme so you can leave them open while testing
Consider adding a “Copy context” button on the right panel — extremely useful when debugging prompts

This kind of visibility will save you a huge amount of time when the story starts drifting or characters behave inconsistently.