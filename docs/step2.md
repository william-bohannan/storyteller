# The Start

1. Collect the 4 answers

Player fills in:

- NAME
- GENRE
- TONE
- CHARACTER
- SITUATION

2. Start Story sends all questions to AI → Generate the Story Seed

The AI should return a structured foundation that includes:

Story title
Short synopsis
Main Plot (with current stage + stakes)
1–2 starting Subplots
Full Protagonist profile (using the player’s name)
2–4 important supporting characters
Starting World State (location, time, atmosphere, key flags)
First Scene (detailed)
Opening choices for the player

3. Save everything into Postgres

Store the generated data into the tables, think REALLY hard here and confirm the database is correctly configured (stories, characters, plots, world_state, scenes, choices, etc.).

4. Return the first scene to the frontend

Player sees the opening scene + choices and the interactive loop begins.
