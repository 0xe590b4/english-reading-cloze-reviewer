# English Reading & Cloze · Process-Based Grading

**English** | [简体中文](README.zh-CN.md)

Kids keep bleeding points on English reading and cloze. Tutoring runs 400–600 RMB an hour and often still doesn't stick. This skill takes a different route: **photograph one finished test paper, and get back not just a score, but where the points were lost, what to teach next — plus a separate check on whether the kid actually learned the method or just learned to copy the marks.**

> One record from the author's own 7th-grader: from Test 6 to Test 7, full-paper accuracy climbed to 29/30 (96.7%); on Test 8, reading + cloze + six-choose-four went 16 for 16. That's a single child's data, not a promise your kid will match it — but it shows one thing: once "going by feel" turns into "leaving a trace at every step," the score moves.

This is a Skill that runs inside an AI assistant (Doubao and similar). Once installed, just send a photo and say "grade this" — no separate app, no other account.

## What you send in, what you get back

Send one finished English paper, and you get a report like this — not just right or wrong:

> **Calibration**: Grade 7 · Star-Level Reading Training · Cloze | Answer key: solved by the assistant (5 confident / 1 disputed)
> **Last action settlement**: A1 done, A2 half done, A3 not done.
>
> **Hard score**: 9/10 (90%), 1 point lost.
> **Process compliance**: 8 of 10 blanks had a prediction word; blank 5 predicted the wrong direction — "marked, but marked wrong," which is worse than not marking at all.
> **Cause**: 0 knowledge gaps, 1 habit gap (no blind guess).
> **Next step**: A1 — write part of speech then direction above every blank, then check the direction holds.
> **Prescription**: root cause is "doesn't blind-guess in cloze" → produce the *Guess First, Then Compare* demo video, and practice 10 minutes of prediction before the next paper.

What you get isn't a score sheet. It's three things wired into a loop:

**① Grade — where the points were lost.**
Strict scoring with no mercy (spelling, plurals, tense, capitalization, word-limit overruns — each one counts), while also reading the marks on the page: did the kid actually circle the question's key word, anchor the question number next to the source sentence, cross out options — or just draw to look busy? Score and process are reported separately, so you can see at a glance whether an answer was earned or guessed.

**② Prescribe — what to teach next.**
It first splits the root cause in two: a *habit* problem (doesn't anchor, doesn't blind-guess, doesn't eliminate) or a *knowledge* problem (tense, word form, articles). The first produces a demo video; the second hands back a rule sheet plus a focused drill. One root cause at a time.

**③ Verify — really learned, or just copying.**
On the next paper it doesn't just look at the score. It gives two reads: what share of questions were done by method this week, and — every two or three papers, unannounced — one fresh question of the same type with no method hints, to see if the kid can still do it. Scores can be pushed up by grinding; whether the method got into the head, a cold test can't fake.

## How it differs from answer apps and tutoring

- An answer app explains "why C." This goes one step further: it tells the kid *how to start the next one*, and checks whether you actually followed the method.
- Tutoring is 400–600 an hour, and the kid goes home to a new passage still guessing. This watches every mark, line by line, each time — one setup, reused for free, and what it saves is the tutoring bill.
- It fixes a habit, not a single question. The core deliverable isn't the answer; it's "next paper, you'll work through it step by step."

## What the demo video looks like (optional)

When a habit issue triggers a prescription, it can also produce a split-screen lesson: passage on the left, questions on the right, the line being discussed lights up while the rest dims, options get crossed out one by one with the reason labeled.

![Demo: passage on the left, questions on the right, the current line lights up](demo/preview.gif)

*Template output above (24s / 1080p). Full video: [`demo/preview.mp4`](demo/preview.mp4). Render it yourself: [`assets/remotion-starter/`](assets/remotion-starter/). The video is a product of the prescription, not a prerequisite for grading — grading alone is already useful.*

## Quick start (3 steps)

1. Install this Skill into your AI assistant (Doubao and similar), or use an environment where it's already installed.
2. Photograph a finished English paper (reading / cloze / six-choose-four / dialogue completion / grammar fill-in — clear enough to read the questions and the handwriting). Attach an answer key if you have one; if not, it solves the paper itself and flags "self-solved, unverified" rather than waiting.
3. Say "grade this." To explain it to the kid, add "make a video."

## Who it's for

- **Parents of middle-schoolers**: want to watch the kid's habits themselves, without paying tens of thousands for "the teacher explains it once."
- **English teachers and tutors**: grade a whole class with one ruler — consistent calibration, no softness.

## Limits

- Covers reading, cloze, six-/seven-choose, dialogue completion, grammar fill-in — five types. Writing, listening, and speaking are out of scope.
- Blurry photos or missing pages: it asks you to re-shoot, never guesses.
- Scoring calibration follows grade and textbook system (default: Grade 7 · Oxford / Star-Level Reading Training). Tell it first if you switch textbook or grade.
- No ghostwriting homework, no exam-question prediction. The output is diagnosis + prescription, not answers done for you.
- The folder holds your kid's error conclusions — keep `progress/` out of public repos.

## File structure

```
english-reading-cloze-reviewer/
├── SKILL.md                      # Main doc: workflow, calibration, trace audit, cause split
├── references/
│   ├── methods.md                # Reading 5-step / cloze 3-step / six-choose linking / trace tiers
│   ├── grading.md                # Strict scoring rules and common missed deductions
│   ├── report-template.md        # Report template + action-discovery rate + falsification rule + example
│   ├── fill-in-blanks.md         # Dialogue-completion reverse method / grammar three-lock form
│   ├── progress.md               # progress ledger: three tables and settlement rules
│   ├── prescription.md           # Cause split (method/knowledge) → topic → drill → verification
│   ├── naked-test.md             # Cold test: triggers, four-way verdict, recording rules
│   └── video-production.md       # Full-flow demo: environment, cross-platform TTS, layout, pitfalls
├── scripts/
│   ├── tally.py                  # Score / accuracy / traces / action-discovery rate from item table
│   ├── persist.py                # One-command write and settle of log / actions / vocab
│   └── make-video.py             # Scene JSON → Lesson.tsx + voiceover script + timeline
└── assets/
    ├── trace-checklist.md        # One-page trace self-check card for the kid
    ├── kid-sheet.md              # Kid's one-pager: fix one thing + three actions
    └── remotion-starter/         # Split-screen lesson video template (Remotion 4)
```

## Changelog

**1.5.0**

- Added cold test (`references/naked-test.md`): every 2–3 papers, one unannounced fresh question of the same type, four-way verdict (internalized / by feel / knowledge gap / trace-dependent).
- Prescription gains cause split (`references/prescription.md`): method causes get a demo video, knowledge causes get a rule sheet + focused drill, with separate verification metrics.
- Added action-discovery rate KPI: share of questions showing the taught action, presented alongside — not replacing — accuracy.
- Mandatory falsification: every conclusion must carry "if next paper still __, this is void."
- Added `scripts/persist.py` one-command ledger write and `scripts/make-video.py` video-skeleton generation.

**1.4.0**

- Added auto-prescription: root cause maps to demo-video topic, pre-paper micro-drill, and next-paper verification metric.
- Video shifted from "explain the lost points" to "full-flow demo," triggered as soon as a root cause is diagnosed.
- Added cold test in `methods.md` §7, exposing "method-dependent" fake progress.

**1.3.0**

- Trace audit moved from two tiers to three (valid / formal / skipped); added `progress/` ledger and A1/A2/A3 action settlement.
- Correlation split by Part; `tally.py` gained `--part` / `--strict` / `--log`.

**1.2.0** — Covers dialogue completion and grammar fill-in.

**1.1.1** — First release: five question types, scoring calibration, five-dimension report.

## License

MIT License, Copyright (c) 2026 djshell. Free to use, modify, and distribute; keep this notice.

Sample questions and template copy are original; no textbook passages are included.

> The repo ships the full `LICENSE`. When packaging for a skill marketplace, some platforms reject extensionless files, so the ZIP omits `LICENSE`; the `license: MIT` in `SKILL.md` and this section stand as the declaration.
