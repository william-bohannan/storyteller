"use client";

import { ChangeEvent, useEffect, useState } from "react";

import { useStorySession } from "@/app/components/StorySession";
import { api } from "@/lib/api";

type ModelOption = {
  id: string;
  name: string;
};

type ProviderOption = {
  id: string;
  name: string;
  configured: boolean;
  models: ModelOption[];
};

type SettingsPayload = {
  provider: string;
  model: string;
  story_started: boolean;
  providers: ProviderOption[];
};

export default function SettingsForm() {
  const { started, endStory } = useStorySession();
  const [providers, setProviders] = useState<ProviderOption[]>([]);
  const [provider, setProvider] = useState("");
  const [model, setModel] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const selected = providers.find((item) => item.id === provider);
  const models = selected?.models ?? [];

  useEffect(() => {
    api<SettingsPayload>("/api/settings")
      .then((data) => {
        setProviders(data.providers);
        setProvider(data.provider);
        setModel(data.model);
      })
      .catch((err: Error) => setMessage(err.message));
  }, []);

  async function persist(nextProvider: string, nextModel: string) {
    setBusy(true);
    setMessage(null);
    try {
      const data = await api<SettingsPayload>("/api/settings", {
        method: "PUT",
        body: JSON.stringify({ provider: nextProvider, model: nextModel }),
      });
      setProviders(data.providers);
      setProvider(data.provider);
      setModel(data.model);
      setStatus("Saved");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Save failed");
    } finally {
      setBusy(false);
    }
  }

  function onProviderChange(event: ChangeEvent<HTMLSelectElement>) {
    const nextProvider = event.target.value;
    const next = providers.find((item) => item.id === nextProvider);
    const nextModel = next?.models.some((item) => item.id === model)
      ? model
      : next?.models[0]?.id || "";
    setProvider(nextProvider);
    setModel(nextModel);
    setStatus(null);
    if (nextModel) {
      void persist(nextProvider, nextModel);
    }
  }

  async function onEndStory() {
    setBusy(true);
    setMessage(null);
    setStatus(null);
    try {
      await endStory();
      setStatus("Story ended");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Request failed");
    } finally {
      setBusy(false);
    }
  }

  function onModelChange(event: ChangeEvent<HTMLSelectElement>) {
    const nextModel = event.target.value;
    setModel(nextModel);
    setStatus(null);
    if (provider && nextModel) {
      void persist(provider, nextModel);
    }
  }

  return (
    <form className="settings" onSubmit={(event) => event.preventDefault()}>
      <h2>Settings</h2>
      <p>Choose the provider and model used to generate stories.</p>

      <label htmlFor="provider">Provider</label>
      <select
        id="provider"
        value={provider}
        onChange={onProviderChange}
        disabled={busy || providers.length === 0}
      >
        {providers.map((item) => (
          <option key={item.id} value={item.id}>
            {item.name}
            {item.configured ? "" : " (key not set)"}
          </option>
        ))}
      </select>
      {selected && !selected.configured ? (
        <p className="error">{selected.name} has no API key configured in .env yet.</p>
      ) : null}

      <label htmlFor="model">Model</label>
      <select
        id="model"
        value={model}
        onChange={onModelChange}
        disabled={busy || models.length === 0}
      >
        {models.map((item) => (
          <option key={item.id} value={item.id}>
            {item.name}
          </option>
        ))}
      </select>
      {status ? <p className="saved">{status}</p> : null}
      {message ? <p className="error">{message}</p> : null}

      {started ? (
        <button
          type="button"
          className="danger"
          onClick={() => void onEndStory()}
          disabled={busy}
        >
          {busy ? "Working…" : "End Story"}
        </button>
      ) : null}
    </form>
  );
}
