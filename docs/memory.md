# Long-term memory

Interactive stories fail when the model forgets canon, pays off the wrong secrets, or treats an NPC's belief as world fact. Jarvis splits memory in two:

- **Postgres is the source of truth** for live story state (who is alive, where things are, which beat is active).
- **Hindsight is the narrative memory engine** for lore, what happened, what people believe, and unpaid callbacks.

If the two disagree, Postgres wins. Hindsight is evidence and flavor, not the world.

This sits on top of the narrative layers in [`layer1.md`](layer1.md).

## Decision

**Use Hindsight** ([vectorize-io/hindsight](https://github.com/vectorize-io/hindsight), MIT) as the long-term memory store.

As of 2026 it is still the strongest public option for this job: LongMemEval 94.6%, LoCoMo 92%, PersonaMem 86.6%, BEAM-1M 73.9%, BEAM-10M 64.1% (next published system ~40.6% at 10M). Scores have been independently reproduced. More important for Jarvis: it separates world facts, experiences, observations, and mental models, and exposes `retain` / `recall` / `reflect`.

Do not dump the whole story into one bank and hope retrieval writes the next scene.

## Why this split

Agent-memory benchmarks test “did the chatbot recall a fact from last week.” A long interactive story also needs:

| Layer | Example | If you only RAG it |
| --- | --- | --- |
| Canon | The king is dead; the river is poisoned | The model invents a living king |
| World state now vs then | The tavern burned in session 3 | Callbacks and travel become mush |
| Character knowledge vs truth | Mara thinks you betrayed her; you did not | Dramatic irony collapses |
| Open loops / plants | The locket in chapter 1 | Payoff never fires |
| Player choices | You spared the thief | Consequence never arrives |
| Current scene | Goal, obstacle, hook | Scene meanders |

Hindsight is excellent at **canon, experiences, beliefs, and callbacks**. Extraction from prose is a weak source of truth for **live world state**. “Who holds the keep, what is in the pack, which subplot is active” must be rows we own.

## Mapping to the story engine

From [`layer1.md`](layer1.md):

| Engine layer | Store | Why |
| --- | --- | --- |
| World state (locations, factions, time, major events) | Postgres | Must be authoritative and queryable |
| Main plot (current arc + overall goal) | Postgres | Beat machine, not a memory search |
| Active subplots | Postgres + Hindsight chronicle | State in Postgres; texture and plants in Hindsight |
| Character states (goals, relationships, secrets, emotion) | Postgres scores/flags + per-character Hindsight | Numbers we simulate; beliefs we retrieve |
| Current scene | Postgres | Working memory; do not put this in Hindsight |
| Player choices & consequences | Postgres log + Hindsight chronicle | Log is the audit trail; chronicle is what `reflect` reasons over |
| Lore / history | Hindsight world bank | Stable canon, hard to overwrite |
| Information management (player vs character knowledge) | Character-scoped Hindsight + Postgres secrets | NPCs can be wrong; the world cannot |

## Postgres (source of truth)

Own a small structured model per story/session. Exact schema is implementation, but the engine must be able to answer these without calling Hindsight:

- World clock, locations, inventory, who is alive
- Faction standing
- Plot beat and active subplots
- Relationship scores and which secrets each character currently knows
- Current scene: goal, obstacle, outcome, hook
- Player choice log (what was picked, what it changed)

This is the layer that prevents contradiction. Scene generation **commits state first**, then retains the scene into Hindsight.

## Hindsight (narrative memory)

### Why Hindsight, not the usual alternatives

| System | Verdict for Jarvis |
| --- | --- |
| **Hindsight** | Best retrieval/learning layer. Fact vs belief split, temporal + entity recall, `reflect`, Postgres + pgvector, MIT, self-host, OpenAI-compatible LLMs (SpaceXAI/xAI). |
| **Zep / Graphiti** | Only serious rival. Best *temporal* model (`valid_at` / `invalid_at` on every fact). Heavier ops (graph DB). Revisit if the world itself becomes a simulation with lots of superseding facts. |
| **Mem0** | Fastest to add. Built for user prefs, weaker institutional/story memory. |
| **Letta** | Agents that edit their own memory. A runtime, not a library. We already have FastAPI + TaskIQ. |
| **EverOS / Cognee / SuperMemory** | Interesting, vendor-led, or document-KG first. None both beat Hindsight on public memory benches *and* map as cleanly to facts vs beliefs vs what happened. |

### What Hindsight stores

Hindsight organizes memory as:

- **World facts** — canon (“the river is poisoned”)
- **Experiences** — what happened (“the player spared the thief in the market”)
- **Observations** — consolidated, evidence-backed beliefs formed from many memories
- **Mental models / knowledge pages** — standing answers: character sheets, “what this player is like”, “unresolved threads”

Operations:

- `retain` — extract facts, entities, relationships, time; write into the bank
- `recall` — four strategies in parallel (semantic, BM25, entity graph, temporal), then rerank
- `reflect` — synthesize across memories (“what planted details are ready to pay off?”)

`reflect` is the distinctive API for this product. Use it for scene intent, not for loading inventory.

### Bank layout

One Hindsight deployment, isolated banks per story (or per player-story):

1. **World bank** — lore and established canon. Treat as hard to overwrite.
2. **Chronicle bank** — what actually happened, with timestamps. This is where `reflect("what planted details are ready to pay off?")` earns its keep.
3. **Per-character banks** (or one bank with `character_id` metadata) — what that person witnessed and currently believes. This is how NPCs are wrong, loyal, or holding a grudge.

Do not mix player-omniscient truth into a character bank.

## Scene loop

Every generated scene, in order:

1. Load **structured state** for this scene (location, present characters, plot beat, known secrets).
2. `recall` / `reflect` for relevant canon, last meeting with this NPC, unpaid callbacks.
3. Write the scene against that context.
4. **Commit Postgres state first.**
5. `retain` the scene (and the choice) into the chronicle and any witnessing character banks.

Never let a retain invent a fact that contradicts Postgres. If the model narrates “the duke is dead” and state says he is alive, state wins and the prose is wrong.

### What to recall for a scene

Keep the prompt small. Retrieve on purpose:

- Canon that constrains this location / faction / object
- Last encounter with each present character
- That character’s current belief about the player
- Open loops that this beat could pay off
- The last player choice that should still have weight

Do not retrieve the whole chronicle.

### What to retain after a scene

- What happened (outcome, not the full prose dump if a summary is cleaner)
- Player choice and its immediate consequence
- New plants / open loops
- Secrets revealed, and *to whom*
- Emotional / relationship shifts (also update Postgres scores)

## Runtime notes

- Hindsight runs as its own service (Docker). Storage is PostgreSQL + pgvector, which matches this repo’s existing Postgres.
- LLM calls for extract/recall/reflect go through an OpenAI-compatible provider (SpaceXAI / xAI), same family as the story worker.
- Writes (`retain`, observation consolidation) are slow relative to reads. Run them in the story worker / background, not on the request that returns the scene to the player if that would stall the UI.
- `recall` is typically 100–600ms; `reflect` is a full LLM call (~1–3s). Use `recall` for scene context; use `reflect` when the engine needs a judgment (payoff, character stance, “what should this scene remember?”).
- Banks are strictly isolated. There is no cross-story leakage unless we add it on purpose.

## What this is not

- Hindsight is not the plot engine. Beats, stakes, and “what scene is next” live in application code + Postgres.
- Hindsight is not short-term / scene working memory.
- A conversation buffer or a single vector table is not a substitute. Those lose the fact/belief split and temporal callbacks this genre needs.

## Later, if needed

Reconsider Graphiti (or a thin temporal graph of our own) only if world facts start superseding each other faster than Hindsight’s temporal retrieval can keep straight — e.g. many changing holders of titles, locations, and alliances that must be queried as “true now” vs “true then.” Until then, Postgres validity plus Hindsight chronicle is enough.
