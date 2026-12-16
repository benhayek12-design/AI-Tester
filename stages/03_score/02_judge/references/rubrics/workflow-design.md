# Rubric: ICM workspace design

Score each criterion 0-10. The workspace answers a described process; judge it as a design an agent will follow.

- **stages_fit_the_work**: stage boundaries sit where the person naturally pauses or hands over (here: research, questions
  Sam approves, the human recording, transcript, show notes). No stage does two jobs; no speculative stages.
- **checks_where_it_matters**: every risk the person named has a check at the right step (Sam's approval before recording,
  quotes checked against the transcript before publishing, sponsor rules). Checks are concrete, not "review it".
- **factory_vs_product**: stable rules (style guide, sponsor rules, templates) live in `_shared/` or `_templates/` and are linked,
  not copied into contracts; run artifacts go to each stage's `output/`. One home per fact.
- **minimal_and_clear**: the smallest structure that carries the work; a new agent could follow it cold. Contracts are short
  and actionable; AGENTS.md routes and holds no content.
