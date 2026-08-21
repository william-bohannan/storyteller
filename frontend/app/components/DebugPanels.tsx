"use client";

import { useCallback, useEffect, useState } from "react";

import { STORY_SESSION_EVENT } from "@/app/components/StorySession";
import { api } from "@/lib/api";

type DebugPayload = {
  active: boolean;
  token_count: number;
  story: {
    title: string | null;
    status: string;
    genres: string[];
    tones: string[];
    main_plot: {
      title: string;
      stage: string | null;
      stakes: string | null;
      summary: string | null;
      status: string;
    } | null;
    subplots: Array<{
      title: string;
      stage: string | null;
      stakes: string | null;
      status: string;
    }>;
    scene: {
      title: string | null;
      goal: string | null;
      conflict: string | null;
      outcome: string | null;
      location: string | null;
    } | null;
    world: {
      location: string | null;
      time: string | null;
      atmosphere: string | null;
      flags: Record<string, unknown>;
    } | null;
    events: Array<{ when: string; text: string }>;
    protagonist: {
      name: string;
      mood: string;
      goals: string[];
      agency: string;
      summary: string | null;
    } | null;
    supporting: Array<{
      name: string;
      role: string;
      mood: string;
      goals: string[];
      relationship_score: number | null;
      secrets: string[];
      summary: string | null;
    }>;
  } | null;
  memory: {
    scene_summaries: Array<{ sequence: number; title: string | null; summary: string }>;
    facts: string[];
    unresolved_threads: Array<{
      title: string;
      kind: string;
      stage: string | null;
      stakes: string | null;
    }>;
  };
  last_context: ContextRecord | null;
  next_context: ContextRecord | null;
};

type ContextRecord = {
  purpose: string;
  provider: string;
  model: string;
  token_count: number;
  sections: Array<{ name: string; text: string }>;
  character_sheets: string[];
  constraints: string[];
};

function formatContext(record: ContextRecord | null): string {
  if (!record) {
    return "";
  }
  const parts = [
    `# ${record.purpose}  (${record.provider}/${record.model})  ~${record.token_count} tokens`,
    "",
    "## Constraints",
    ...record.constraints.map((item) => `- ${item}`),
    "",
    "## Character sheets",
    ...record.character_sheets.map((item) => item + "\n"),
    "## Sections",
    ...record.sections.flatMap((section) => [`### ${section.name}`, section.text, ""]),
  ];
  return parts.join("\n");
}

function Block({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="debug-block">
      <h4>{title}</h4>
      {children}
    </section>
  );
}

export default function DebugPanels() {
  const [leftOpen, setLeftOpen] = useState(false);
  const [rightOpen, setRightOpen] = useState(false);
  const [data, setData] = useState<DebugPayload | null>(null);
  const [copied, setCopied] = useState(false);

  const refresh = useCallback(() => {
    api<DebugPayload>("/api/debug/story")
      .then(setData)
      .catch(() => setData(null));
  }, []);

  useEffect(() => {
    refresh();
    window.addEventListener(STORY_SESSION_EVENT, refresh);
    const timer = window.setInterval(refresh, 4000);
    return () => {
      window.removeEventListener(STORY_SESSION_EVENT, refresh);
      window.clearInterval(timer);
    };
  }, [refresh]);

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      const target = event.target as HTMLElement | null;
      if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA")) {
        return;
      }
      if (event.key === "[") {
        event.preventDefault();
        setLeftOpen((open) => !open);
      } else if (event.key === "]") {
        event.preventDefault();
        setRightOpen((open) => !open);
      } else if (event.key === "Escape") {
        setLeftOpen(false);
        setRightOpen(false);
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  async function copyContext() {
    const text = formatContext(data?.next_context || data?.last_context || null);
    if (!text) {
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      setCopied(false);
    }
  }

  const story = data?.story;
  const next = data?.next_context;
  const last = data?.last_context;

  return (
    <>
      <button
        type="button"
        className={leftOpen ? "debug-handle left active" : "debug-handle left"}
        aria-pressed={leftOpen}
        title="Story state (shortcut [ )"
        onClick={() => setLeftOpen((open) => !open)}
      >
        State
      </button>
      <button
        type="button"
        className={rightOpen ? "debug-handle right active" : "debug-handle right"}
        aria-pressed={rightOpen}
        title="AI memory (shortcut ] )"
        onClick={() => setRightOpen((open) => !open)}
      >
        Memory
      </button>

      {leftOpen ? (
        <aside className="debug-panel left" aria-label="Story and character state">
          <div className="debug-half">
            <h3>Story progression</h3>
            {!story ? (
              <p className="debug-empty">No active story.</p>
            ) : (
              <>
                <Block title="Main plot">
                  <strong>{story.main_plot?.title || "—"}</strong>
                  <p>Stage: {story.main_plot?.stage || "—"}</p>
                  <p>Stakes: {story.main_plot?.stakes || "—"}</p>
                </Block>
                <Block title="Active subplots">
                  {story.subplots.length === 0 ? (
                    <p>—</p>
                  ) : (
                    story.subplots.map((item) => (
                      <p key={item.title}>
                        <strong>{item.title}</strong>
                        <br />
                        {item.stage || item.status}
                      </p>
                    ))
                  )}
                </Block>
                <Block title="Current scene">
                  <strong>{story.scene?.title || "—"}</strong>
                  <p>Goal: {story.scene?.goal || "—"}</p>
                  <p>Conflict: {story.scene?.conflict || "—"}</p>
                  <p>Outcome: {story.scene?.outcome || "open"}</p>
                </Block>
                <Block title="World state">
                  <p>
                    {story.world?.location || "—"} · {story.world?.time || "—"}
                  </p>
                  <p>{story.world?.atmosphere || "—"}</p>
                  <ul>
                    {Object.entries(story.world?.flags || {}).map(([key, value]) => (
                      <li key={key}>
                        {key}: {String(value)}
                      </li>
                    ))}
                  </ul>
                </Block>
                <Block title="Recent events">
                  <ul>
                    {story.events.map((item) => (
                      <li key={item.when + item.text}>{item.text}</li>
                    ))}
                  </ul>
                </Block>
              </>
            )}
          </div>
          <div className="debug-half">
            <h3>Character status</h3>
            {!story?.protagonist ? (
              <p className="debug-empty">No characters yet.</p>
            ) : (
              <>
                <Block title="Protagonist">
                  <strong>{story.protagonist.name}</strong>
                  <p>Mood: {story.protagonist.mood}</p>
                  <p>Agency: {story.protagonist.agency}</p>
                  <p>Goals: {story.protagonist.goals.join("; ") || "—"}</p>
                </Block>
                <Block title="Supporting">
                  {story.supporting.map((item) => (
                    <p key={item.name}>
                      <strong>{item.name}</strong> ({item.role})
                      <br />
                      Rel {item.relationship_score ?? "—"} · {item.mood}
                      <br />
                      {item.goals[0] || item.summary || "—"}
                    </p>
                  ))}
                </Block>
              </>
            )}
          </div>
        </aside>
      ) : null}

      {rightOpen ? (
        <aside className="debug-panel right" aria-label="AI memory and context">
          <div className="debug-half">
            <h3>Hindsight</h3>
            {!data?.active ? (
              <p className="debug-empty">Nothing remembered yet.</p>
            ) : (
              <>
                <Block title="Scene summaries">
                  {data.memory.scene_summaries.map((item) => (
                    <p key={item.sequence}>
                      <strong>
                        {item.sequence}. {item.title || "Untitled"}
                      </strong>
                      <br />
                      {item.summary}
                    </p>
                  ))}
                </Block>
                <Block title="Tracked facts">
                  <ul>
                    {data.memory.facts.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </Block>
                <Block title="Unresolved threads">
                  {data.memory.unresolved_threads.map((item) => (
                    <p key={item.title}>
                      <strong>{item.title}</strong> ({item.kind})
                      <br />
                      {item.stage || item.stakes || "open"}
                    </p>
                  ))}
                </Block>
              </>
            )}
          </div>
          <div className="debug-half">
            <div className="debug-heading-row">
              <h3>Context window</h3>
              <button type="button" className="debug-copy" onClick={() => void copyContext()}>
                {copied ? "Copied" : "Copy context"}
              </button>
            </div>
            <p className="debug-tokens">
              ~{data?.token_count || 0} tokens
              {next?.model ? ` · ${next.provider}/${next.model}` : ""}
            </p>
            <Block title="Constraints">
              <ul>
                {(next?.constraints || []).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </Block>
            <Block title="Character sheets">
              {(next?.character_sheets || []).map((item) => (
                <pre key={item.slice(0, 24)}>{item}</pre>
              ))}
            </Block>
            <Block title="Prompt sections">
              {(next?.sections || []).map((section) => (
                <details key={section.name}>
                  <summary>{section.name}</summary>
                  <pre>{section.text}</pre>
                </details>
              ))}
            </Block>
            {last ? (
              <Block title="Last call">
                <p>
                  {last.purpose} · ~{last.token_count} tokens
                </p>
              </Block>
            ) : (
              <p className="debug-empty">Last prompt not stored for this session.</p>
            )}
          </div>
        </aside>
      ) : null}
    </>
  );
}
