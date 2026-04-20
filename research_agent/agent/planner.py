"""Lightweight query decomposition prompt for the research agent."""

PLANNER_INSTRUCTION = """\
Before you call any tool, decompose the user's query into:
  1. The core goal (what kind of opportunities, in what market/region/vertical)
  2. The minimum evidence required (e.g., market size data + at least one competitor scan)
  3. Which tools you will call first and why

Write this plan as your first 'Thought' in the ReAct loop. Keep it under 8 lines.
"""
