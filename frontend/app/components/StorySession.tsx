"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { api } from "@/lib/api";

export const STORY_SESSION_EVENT = "jarvis:story-session";

export type SceneChoice = {
  id: string;
  label: string;
  selected: boolean;
};

export type SceneRead = {
  id: string;
  title: string | null;
  body: string;
  location: string | null;
};

export type StorySetup = {
  started: boolean;
  story_id: string | null;
  title: string | null;
  synopsis: string | null;
  player_name: string;
  genres: string[];
  tones: string[];
  main_character: string;
  starting_situation: string;
  genre_options: string[];
  tone_options: string[];
  scene: SceneRead | null;
  choices: SceneChoice[];
  error: string | null;
};

type SetupFields = Pick<
  StorySetup,
  "player_name" | "genres" | "tones" | "main_character" | "starting_situation"
>;

type StorySessionValue = {
  started: boolean | null;
  setup: StorySetup | null;
  startStory: () => Promise<void>;
  endStory: () => Promise<void>;
  saveSetup: (fields: Partial<SetupFields>) => Promise<void>;
  applySession: (data: StorySetup) => void;
};

const StorySessionContext = createContext<StorySessionValue | null>(null);

export function StorySessionProvider({ children }: { children: React.ReactNode }) {
  const [started, setStarted] = useState<boolean | null>(null);
  const [setup, setSetup] = useState<StorySetup | null>(null);

  const apply = useCallback((data: StorySetup) => {
    setSetup(data);
    setStarted(data.started);
  }, []);

  const refresh = useCallback(async () => {
    const data = await api<StorySetup>("/api/stories/session");
    apply(data);
  }, [apply]);

  useEffect(() => {
    refresh().catch(() => setStarted(false));
  }, [refresh]);

  const startStory = useCallback(async () => {
    const data = await api<StorySetup>("/api/stories/start", { method: "POST" });
    apply(data);
    window.dispatchEvent(new Event(STORY_SESSION_EVENT));
  }, [apply]);

  const endStory = useCallback(async () => {
    const data = await api<StorySetup>("/api/stories/end", { method: "POST" });
    apply(data);
    window.dispatchEvent(new Event(STORY_SESSION_EVENT));
  }, [apply]);

  const saveSetup = useCallback(
    async (fields: Partial<SetupFields>) => {
      const data = await api<StorySetup>("/api/stories/session", {
        method: "PUT",
        body: JSON.stringify(fields),
      });
      apply(data);
    },
    [apply],
  );

  const value = useMemo(
    () => ({ started, setup, startStory, endStory, saveSetup, applySession: apply }),
    [started, setup, startStory, endStory, saveSetup, apply],
  );

  return (
    <StorySessionContext.Provider value={value}>{children}</StorySessionContext.Provider>
  );
}

export function useStorySession() {
  const value = useContext(StorySessionContext);
  if (!value) {
    throw new Error("useStorySession must be used within StorySessionProvider");
  }
  return value;
}
