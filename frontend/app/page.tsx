"use client";

import { useEffect, useState } from "react";

import AppHeader from "@/app/components/AppHeader";
import DebugPanels from "@/app/components/DebugPanels";
import StoryPlay from "@/app/components/StoryPlay";
import StorySetup from "@/app/components/StorySetup";
import { StorySessionProvider } from "@/app/components/StorySession";
import { api } from "@/lib/api";

type User = {
  username: string;
  debug?: boolean;
};

function HomePageInner() {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    api<User>("/api/auth/me")
      .then((current) => setUser(current))
      .catch(() => setUser(null));
  }, []);

  return (
    <main>
      <AppHeader username={user?.username ?? null} />
      <StorySetup />
      <StoryPlay />
      {user?.debug ? <DebugPanels /> : null}
    </main>
  );
}

export default function HomePage() {
  return (
    <StorySessionProvider>
      <HomePageInner />
    </StorySessionProvider>
  );
}
