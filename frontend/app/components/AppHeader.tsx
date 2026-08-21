"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import SettingsForm from "@/app/components/SettingsForm";
import { api } from "@/lib/api";

function CogIcon() {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
      <path
        fill="currentColor"
        d="M19.14 12.94c.04-.31.06-.63.06-.94s-.02-.63-.06-.94l2.03-1.58a.5.5 0 0 0 .12-.64l-1.92-3.32a.5.5 0 0 0-.6-.22l-2.39.96c-.46-.36-1.02-.67-1.63-.94l-.36-2.54a.5.5 0 0 0-.5-.42h-3.84a.5.5 0 0 0-.5.42l-.36 2.54c.61.27-1.17.58-1.63.94l-2.39-.96a.5.5 0 0 0-.6.22L2.77 8.84a.5.5 0 0 0 .12.64l2.03 1.58c-.04.31-.06.63-.06-.94s.02.63.06.94L2.89 13.94a.5.5 0 0 0-.12.64l1.92 3.32c.14.24.4.34.64.22l2.39-.96c.46.36 1.02.67 1.63.94l.36 2.54c.05.24.26.42.5.42h3.84c.24 0 .45-.18.5-.42l.36-2.54c.61-.27 1.17-.58 1.63-.94l2.39.96c.24.12.5.02.64-.22l1.92-3.32a.5.5 0 0 0-.12-.64l-2.03-1.58zM12 15.5A3.5 3.5 0 1 1 12 8.5a3.5 3.5 0 0 1 0 7z"
      />
    </svg>
  );
}

export default function AppHeader({ username }: { username: string | null }) {
  const router = useRouter();
  const [settingsOpen, setSettingsOpen] = useState(false);

  async function onLogout() {
    await api("/api/auth/logout", { method: "POST" });
    router.replace("/login");
    router.refresh();
  }

  return (
    <>
      <header className="topbar">
        <div className="brand">
          <h1>
            <Link href="/">JARVIS</Link>
          </h1>
          <p className="tagline">Storyteller</p>
        </div>
        <div className="session">
          {username ? <span>{username}</span> : null}
          <button type="button" className="secondary" onClick={onLogout}>
            Log out
          </button>
          <button
            type="button"
            className={settingsOpen ? "icon active" : "icon"}
            aria-label={settingsOpen ? "Close settings" : "Settings"}
            title={settingsOpen ? "Close settings" : "Settings"}
            aria-pressed={settingsOpen}
            aria-expanded={settingsOpen}
            onClick={() => setSettingsOpen((open) => !open)}
          >
            <CogIcon />
          </button>
        </div>
      </header>
      {settingsOpen ? <SettingsForm /> : null}
    </>
  );
}
