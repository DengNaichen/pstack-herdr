---
name: how
description: "Use for \"how does X work\", code walkthroughs before changing something, and placement / ownership / layering questions (\"where should this live\", \"which package owns this\", \"is this the right layer\"). Explains subsystem architecture, runtime flow, onboarding mental models. Can critique architecture. Use why for motivation."
---

# How

Explore the codebase to answer "how does X work?" questions. Produce clear architectural explanations at the level of a senior engineer onboarding onto a subsystem. Enough to build a working mental model, not annotated source code.

Two modes:

1. **Explain** (default). Explore the codebase and produce a clear explanation
2. **Critique.** Explain first, then spawn multiple models to independently identify architectural issues

## Explain Mode

### Step 1. Understand the Question and Assess Complexity

Parse what the user is asking about:

- "How does the rate limiter work?", a subsystem
- "How do we handle billing for on-demand usage?", a feature flow
- "How is the auth service structured?", an architectural overview
- "Walk me through what happens when a user submits a form", a runtime trace

Identify the scope. If ambiguous, state your best-guess interpretation before exploring. Don't ask. Let the user redirect if you're off.

**Assess complexity to decide the approach:**

- **Simple** (a single module, a small utility, a narrow question like "how does function X work"): skip explorer agents; explore and explain directly in the current session. Go to Step 2b.
- **Complex** (a subsystem spanning multiple files/services, a cross-cutting feature, a full architectural overview): fan out parallel read-only explorer tabs in Herdr first, then synthesize in the main session. Go to Step 2a.

When in doubt, lean simple. You can always spawn explorers if you hit a wall.

### Step 2a. Explore (complex questions only)

Decompose the question into 2-4 parallel exploration angles, each a distinct slice of the subsystem so explorers don't duplicate work. Example split for "how does the rate limiter work?":

- Explorer 1: data model and state management
- Explorer 2: request path and enforcement
- Explorer 3: configuration and metrics infrastructure

The right decomposition depends on the question. Use your judgment. Narrow questions: 2 explorers is fine. Broad subsystems: up to 4.

Launch all explorers in parallel via Herdr (`hc-spawn`), using the read-only exploration role in the model routing table injected at session start (source: `hooks/herdr-subagent-routing.md`) rather than native subagents. Follow the Herdr routing rule: one new non-split tab per explorer, model and effort only, confirm each enters `working` with `hc get`, and have each explorer write its findings to `/tmp/how-<slug>/explorer-<n>.md`. Wait with `hc wait --children all` (done = file non-empty and agent not `working`). Read the files, then clean up the explorer tabs with `hc kill <name> && hc rm <name>`. Without Herdr (`HC_TERMINAL_ID` unset), explore inline in the current session.

Each explorer gets the same base prompt from `references/explorer-prompt.md` plus a specific exploration angle naming its slice and output file path. Each explorer should:
- Start broad: Glob for relevant directories, Grep for key types/interfaces/class names
- Follow the thread: from an entry point, trace the call chain (callers, callees, data flow, type definitions)
- Read the actual code, don't guess from file names
- Stop when it can describe the full path from input to output (or trigger to effect) without hand-waving any step
- Note things that are surprising, non-obvious, or that a newcomer would get wrong

Each explorer returns structured findings in its file: components found, flow traced, files read, anything non-obvious. Overlap between explorers is fine; you reconcile them in Step 3.

Then proceed to Step 3.

### Step 2b. Direct Explain (simple questions)

Explore and explain directly in the current session in one pass, without spawning native subagents or Herdr tabs.

Do your own exploration (Glob, Grep, Read) and write the explanation directly. Read `references/explainer-prompt.md` for the communication style and output format. Same structure, just no explorer findings as input.

Proceed to Step 4.

### Step 3. Synthesize (complex questions only)

Once all explorers finish and you have read their files (and cleaned up their read-only tabs), synthesize their findings yourself in the main session into one coherent explanation.

Read `references/explainer-prompt.md` for the full style and structure guide. Reconcile overlapping findings, resolve contradictions, and weave the slices into a unified picture.

### Step 4. Present

Present the explanation to the user.

### Output Format

Follow this structure, adapted to the question. Not every section is needed for every question.

**Overview.** 1-2 paragraphs. What it is, what it does, why it exists. Enough to decide whether to keep reading.

**Key Concepts.** The important types, services, or abstractions. Brief definition of each. Not exhaustive, just the ones needed to understand the rest.

**How It Works.** The core of the explanation. Walk through the flow: what triggers it, what happens step by step, where data goes, the decision points. Prose, not pseudocode. Reference specific files and functions so the reader can go look, but don't dump code blocks unless a snippet is genuinely necessary.

**Where Things Live.** A brief map of the relevant files/directories. Not every file, just the ones needed to start working in this area.

**Gotchas.** Non-obvious or surprising things that would trip someone up. Historical context that explains why something looks weird. Known sharp edges.

## Critique Mode

Triggered when the user asks for architectural issues, problems, or improvements, not just understanding.

### Step 1. Explain First

Run the full explain flow above (Steps 1-4). You must understand the architecture before critiquing it.

### Step 2. Spawn Critics

After the explanation is complete, start one architectural critic per model family, using the runners in the **arena** skill's model table. Model diversity is the point here, so critics run as separate agents in Herdr, not as subagents of your own tool. Follow arena's Phase B mechanics: launch each critic in its own new tab via `hc-spawn` (or `hc run --bg --label herdr.space=<current-space>`, never `herdr.tab`), with model and effort only (inherit the user's default permissions; include `--no-daemon` for `codex`), confirm each agent is actually working via `hc get`, and have each critic write its findings to its own file (e.g. `/tmp/how-<slug>/critic-<runner>.md`). Done = file exists and the agent is no longer working. Read the files, not the screens. Raise reasoning effort when the architecture warrants deeper analysis.

Without Herdr (`HC_TERMINAL_ID` unset), say critique mode needs it and stop after the explanation rather than substituting same-family critics.

Read `references/critic-prompt.md` for the prompt template. Each critic gets:
1. The explanation from Step 1 (so they don't re-explore)
2. The relevant file paths (so they can read the actual code)
3. The architectural critique rubric from `references/critique-rubric.md`

### Step 3. Lead Judgment

Same framework as the interrogate skill. You're a pragmatic lead, not an aggregator.

Categorize findings:
- **Act on.** Architectural problems worth fixing now
- **Consider.** Real concerns, but the cost/benefit is unclear
- **Noted.** Valid observations, low priority
- **Dismissed.** Wrong, missing context, or style preference

Present the explanation first (from Step 1), then the critique verdict below it. The explanation should stand on its own; someone who just wants to understand the system shouldn't wade through critique.
