"use client";

import { useEffect, useRef, useState } from "react";

import { useStorySession } from "@/app/components/StorySession";

function toggleValue(list: string[], value: string): string[] {
  return list.includes(value) ? list.filter((item) => item !== value) : [...list, value];
}

export default function StorySetup() {
  const { started, setup, startStory, saveSetup } = useStorySession();
  const [playerName, setPlayerName] = useState("");
  const [genres, setGenres] = useState<string[]>([]);
  const [tones, setTones] = useState<string[]>([]);
  const [mainCharacter, setMainCharacter] = useState("");
  const [startingSituation, setStartingSituation] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const saveTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const genreOptions = setup?.genre_options ?? [];
  const toneOptions = setup?.tone_options ?? [];

  useEffect(() => {
    setPlayerName(setup?.player_name ?? "");
    setGenres(setup?.genres ?? []);
    setTones(setup?.tones ?? []);
    setMainCharacter(setup?.main_character ?? "");
    setStartingSituation(setup?.starting_situation ?? "");
  }, [setup]);

  useEffect(() => {
    return () => {
      if (saveTimer.current) {
        clearTimeout(saveTimer.current);
      }
    };
  }, []);

  function queueSave(
    fields: Partial<{
      player_name: string;
      genres: string[];
      tones: string[];
      main_character: string;
      starting_situation: string;
    }>,
  ) {
    if (saveTimer.current) {
      clearTimeout(saveTimer.current);
    }
    saveTimer.current = setTimeout(() => {
      saveSetup(fields).catch((err: Error) => setMessage(err.message));
    }, 400);
  }

  async function onStart() {
    const missing: string[] = [];
    if (!playerName.trim()) missing.push("YOUR NAME");
    if (genres.length === 0) missing.push("GENRE");
    if (tones.length === 0) missing.push("TONE");
    if (!mainCharacter.trim()) missing.push("CHARACTER");
    if (!startingSituation.trim()) missing.push("SITUATION");
    if (missing.length) {
      setMessage("Fill in " + missing.join(", ") + " before starting");
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      if (saveTimer.current) {
        clearTimeout(saveTimer.current);
        saveTimer.current = null;
      }
      await saveSetup({
        player_name: playerName,
        genres,
        tones,
        main_character: mainCharacter,
        starting_situation: startingSituation,
      });
      await startStory();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  if (started) {
    return null;
  }

  return (
    <section className="story-setup">
      <div className="questions">
        <div className="question">
          <label htmlFor="player-name">YOUR NAME</label>
          <input
            id="player-name"
            value={playerName}
            onChange={(event) => {
              const value = event.target.value;
              setPlayerName(value);
              queueSave({ player_name: value });
            }}
            autoComplete="nickname"
          />
        </div>

        <div className="question">
          <span className="question-label">GENRE</span>
          <div className="badges" role="group" aria-label="Genre">
            {genreOptions.map((item) => (
              <button
                key={item}
                type="button"
                className={genres.includes(item) ? "badge active" : "badge"}
                aria-pressed={genres.includes(item)}
                onClick={() => {
                  const next = toggleValue(genres, item);
                  setGenres(next);
                  queueSave({ genres: next });
                }}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="question">
          <span className="question-label">TONE</span>
          <div className="badges" role="group" aria-label="Tone">
            {toneOptions.map((item) => (
              <button
                key={item}
                type="button"
                className={tones.includes(item) ? "badge active" : "badge"}
                aria-pressed={tones.includes(item)}
                onClick={() => {
                  const next = toggleValue(tones, item);
                  setTones(next);
                  queueSave({ tones: next });
                }}
              >
                {item}
              </button>
            ))}
          </div>
        </div>

        <div className="question">
          <label htmlFor="main-character">CHARACTER</label>
          <p className="example">
            Example: A stubborn 12-year-old clockmaker’s apprentice with copper-dusted
            hair, a missing left glove, and a pocket full of broken gears they swear
            they can fix.
          </p>
          <textarea
            id="main-character"
            value={mainCharacter}
            onChange={(event) => {
              const value = event.target.value;
              setMainCharacter(value);
              queueSave({ main_character: value });
            }}
          />
        </div>

        <div className="question">
          <label htmlFor="starting-situation">SITUATION</label>
          <p className="example">
            Example: The river market is packing up for the night when the last lantern
            barge starts to pull away — and the character realizes the locked music box
            they were hired to deliver is still sitting on the dock.
          </p>
          <textarea
            id="starting-situation"
            value={startingSituation}
            onChange={(event) => {
              const value = event.target.value;
              setStartingSituation(value);
              queueSave({ starting_situation: value });
            }}
          />
        </div>
      </div>

      <button
        type="button"
        onClick={() => void onStart()}
        disabled={busy || started === null}
      >
        {busy ? "Starting…" : "Start Story"}
      </button>
      {message ? <p className="error">{message}</p> : null}
    </section>
  );
}
