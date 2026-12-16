---
title: Design an ICM workspace from a messy description
description: 'turn a weekly podcast process into an ICM pipeline: map, numbered stages, contracts, checks'
difficulty: hard
max_tokens: 24000
scoring:
- method: icm_workspace
  weight: 0.6
  min_stages: 4
  must_mention:
  - sponsor
  - transcript
  - Sam
- method: judge
  weight: 0.4
---
# Design an ICM workspace from a messy description

The model is the architect: it must find the stages, checks and shared rules in a person's own words and write a workspace an agent can follow. A script checks the ICM rules (60%); the judge rates the design (40%).

## Prompt
A podcaster describes their weekly process:

> I run a two-person interview podcast, one episode a week. Every week I pick a guest from a list I keep,
> research them (their books, recent talks, past interviews) and write 10 to 12 questions. My co-host Sam has to
> approve the questions before we record: the two times we skipped that, the episodes went badly. We record on
> Thursday; that part stays human. A transcription service then sends us a raw transcript, full of "um"s and speaker
> labels like SPEAKER_1. From the transcript I write the show notes and pull three short quotes for social media.
> Sponsor reads must follow each sponsor's rules exactly (every sponsor sends a rules sheet), and everything we
> publish has to match our style guide: warm, plain words, no hype. Before publishing I check every quote in the
> show notes against the transcript, because we once misquoted a guest. I want an AI agent to help with every step
> except the recording.

Design an ICM (Interpretable Context Methodology) workspace for an AI agent to run this process. ICM rules:

- `AGENTS.md` at the root is the map: where things live and which folder handles which task. At most 60 lines; it routes and holds no content.
- `CLAUDE.md` is exactly one line, `@AGENTS.md`, so Claude Code reads the map.
- A root `CONTEXT.md` describes the pipeline in a few lines.
- The work happens in numbered stage folders, `stages/01_<kebab-name>/`, `stages/02_.../` and so on, in order, with no gaps.
  Each has a `CONTEXT.md` with four sections: `## Inputs` (exact paths in backticks, relative to that folder:
  the previous stage's output as `../02_<name>/output/<file>`, shared files as `../../_shared/<file>`),
  `## Process` (numbered steps), `## Outputs` (files written to that stage's `output/`) and `## Check`
  (who or what checks it: a person, or a script that writes `check.md` with `pass` or `fail: <why>`).
  Every stage after the first reads the previous stage's output.
- Stable reference material (rules, voice, templates) lives in `_shared/` and `_templates/`; contracts link to it instead of copying it.
- Keep it as small as the work allows. Do not write any `output/` files.

Write every file of the workspace in this format, one after another, with nothing else between them:

```
=== FILE: path/from/workspace/root.md ===
the file's contents
```

## Reference answer
````text
=== FILE: AGENTS.md ===
# Podcast workspace - one interview episode a week

## Routing
| Task | Go to |
|---|---|
| Research this week's guest | [stages/01_guest-research/](stages/01_guest-research/CONTEXT.md) |
| Draft the questions for Sam | [stages/02_questions/](stages/02_questions/CONTEXT.md) |
| Clean the raw transcript after recording | [stages/03_transcript/](stages/03_transcript/CONTEXT.md) |
| Write show notes, sponsor read and quotes | [stages/04_show-notes/](stages/04_show-notes/CONTEXT.md) |
| Voice and sponsor rules | `_shared/` |

## Rules
- Read the stage's CONTEXT.md first; load only what it lists.
- A stage starts only when the previous stage's check has passed.
- Recording stays human: the agent never touches stage 02 output after Sam signs off.

=== FILE: CLAUDE.md ===
@AGENTS.md

=== FILE: CONTEXT.md ===
# Podcast pipeline

Research, then questions (Sam approves), then the human recording, then transcript, then show notes.
Factory: `_shared/` (style guide, sponsor rules) and `_templates/`. Product: each stage's `output/`.

=== FILE: _shared/style-guide.md ===
# Style guide

Warm, plain words, no hype ("game-changing", "revolutionary" are out). Short sentences. Guests by full name first, then first name.

=== FILE: _shared/sponsors.md ===
# Sponsor rules

One section per sponsor, copied from the rules sheet they send: required wording, banned claims, length.

=== FILE: _templates/questions.md ===
# Questions for <guest>

1. ...
(10 to 12 questions; mark the two must-ask ones with *)

=== FILE: stages/01_guest-research/CONTEXT.md ===
# 01_guest-research - what to know about this week's guest

## Inputs
- Working (this run): the guest's name, written by a person in `input/guest.md`
- Reference (every run): `../../_shared/style-guide.md`

## Process
1. Gather the guest's books, recent talks and past interviews.
2. Note five themes worth asking about, with a source for each.

## Outputs
- `research.md` -> `output/`

## Check
A person skims the themes and strikes any that are wrong or stale before questions are drafted.

=== FILE: stages/02_questions/CONTEXT.md ===
# 02_questions - questions Sam approves

## Inputs
- Working (this run): `../01_guest-research/output/research.md`
- Reference (every run): `../../_templates/questions.md`
- Reference (every run): `../../_shared/style-guide.md`

## Process
1. Copy the template and write 10 to 12 questions from the research themes.
2. Mark the two must-ask questions.

## Outputs
- `questions.md` -> `output/`

## Check
Sam, the co-host, approves the questions (edits them in place) before Thursday's recording. Nothing is recorded without that approval.

=== FILE: stages/03_transcript/CONTEXT.md ===
# 03_transcript - a clean transcript

## Inputs
- Working (this run): `../02_questions/output/questions.md` (the guest's name and topics)
- Working (this run): the raw transcript from the service, dropped by a person into `input/raw.txt`

## Process
1. Replace speaker labels with names; remove fillers ("um", "you know") without changing meaning.
2. Keep timestamps every few minutes.

## Outputs
- `transcript.md` -> `output/`

## Check
A script compares word counts with the raw file and writes `check.md`: pass, or fail if more than 15% of the words were removed.

=== FILE: stages/04_show-notes/CONTEXT.md ===
# 04_show-notes - show notes, sponsor read and three quotes

## Inputs
- Working (this run): `../03_transcript/output/transcript.md`
- Reference (every run): `../../_shared/style-guide.md`
- Reference (every run): `../../_shared/sponsors.md`

## Process
1. Write the show notes in the style guide's voice.
2. Write the sponsor read exactly to that sponsor's rules.
3. Pick three short quotes for social media, each copied word for word from the transcript.

## Outputs
- `show-notes.md` and `quotes.md` -> `output/`

## Check
A script checks every quote appears word for word in the transcript and writes `check.md`; then a person reads the notes and the sponsor read before publishing.
````

## Judge notes
A strong design has a stage per natural pause: research, questions (Sam approves before recording), the recording stays human (not a stage, or explicitly outside the agent), transcript clean-up, show notes with the sponsor read and quotes. The quote-versus-transcript check and the sponsor rules must appear at the show-notes step. Style guide and sponsor rules belong in _shared/, a questions template in _templates/. Penalise stages that do two jobs, rules copied into several contracts, vague checks, and extra speculative stages.
