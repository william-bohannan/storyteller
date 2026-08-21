"use client";

import { useState } from "react";

import { STORY_SESSION_EVENT, useStorySession } from "@/app/components/StorySession";
import { api } from "@/lib/api";
import type { StorySetup } from "@/app/components/StorySession";

export default function StoryPlay() {
  const { started, setup, applySession } = useStorySession();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  if (!started || !setup?.scene) {
    return null;
  }

  const paragraphs = setup.scene.body
    .split(/\n{2,}/)
    .map((part) => part.trim())
    .filter(Boolean);
  const locked = setup.choices.some((item) => item.selected);

  async function onChoose(choiceId: string) {
    if (!setup?.story_id || locked || busyId) {
      return;
    }
    setBusyId(choiceId);
    setMessage(null);
    try {
      const data = await api<StorySetup>(
        `/api/stories/${setup.story_id}/choices/${choiceId}`,
        { method: "POST" },
      );
      applySession(data);
      window.dispatchEvent(new Event(STORY_SESSION_EVENT));
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Choice failed");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <article className="scene">
      {setup.title ? <h2>{setup.title}</h2> : null}
      {setup.scene.location ? (
        <p className="scene-meta">{setup.scene.location}</p>
      ) : null}
      {setup.scene.title ? <h3>{setup.scene.title}</h3> : null}
      {paragraphs.map((part, index) => (
        <p key={index}>{part}</p>
      ))}
      <div className="choices">
        {setup.choices.map((choice) => (
          <button
            key={choice.id}
            type="button"
            className={choice.selected ? "choice active" : "choice"}
            disabled={Boolean(busyId) || (locked && !choice.selected)}
            onClick={() => void onChoose(choice.id)}
          >
            {choice.label}
          </button>
        ))}
      </div>
      {message ? <p className="error">{message}</p> : null}
    </article>
  );
}
