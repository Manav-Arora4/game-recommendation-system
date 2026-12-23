import { useState } from "react";
import { AlertCircle, Loader2, Play } from "lucide-react";
import { SteamImage } from "./SteamImage";
import { connectSteamId, getSteamLoginUrl } from "../services/api";

interface OnboardingPanelProps {
  onComplete: () => void;
}

// Cover art for the wall beside the sign-in form, one array per column
const COVER_COLUMNS = [
  [1245620, 620, 413150],
  [1086940, 292030, 367520],
  [1174180, 1145360, 1091500],
];

export function OnboardingPanel({ onComplete }: OnboardingPanelProps) {
  const [steamId, setSteamId] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState<"id" | "demo" | "steam" | null>(null);

  const connect = async (value: string, kind: "id" | "demo") => {
    setErrorMsg(null);
    setBusy(kind);
    try {
      const data = await connectSteamId(value);
      if (!data?.access_token) throw new Error("The server sent an invalid response. Please try again.");
      localStorage.setItem("steam_jwt_token", data.access_token);
      localStorage.setItem("steam_user_id", value);
      onComplete();
    } catch (e: any) {
      setErrorMsg(e.message || "Couldn't reach the server. Please try again.");
    } finally {
      setBusy(null);
    }
  };

  const signInWithSteam = async () => {
    setErrorMsg(null);
    setBusy("steam");
    try {
      const url = await getSteamLoginUrl();
      if (!url) throw new Error();
      window.location.href = url;
    } catch {
      setErrorMsg("Couldn't start Steam sign-in. Please try again in a minute.");
      setBusy(null);
    }
  };

  return (
    <section className="grid items-center gap-10 lg:grid-cols-[minmax(0,1.05fr)_minmax(0,1fr)]">
      <div className="max-w-xl py-4">
        <h1 className="font-display uppercase text-5xl sm:text-6xl xl:text-7xl leading-[1.02] text-balance">
          Find your next favourite game
        </h1>
        <p className="mt-4 max-w-md text-base text-dim">
          Recommendations from your Steam library and playtime, each with the reason it was picked.
        </p>

        <div className="mt-8 flex flex-wrap gap-3">
          <button
            onClick={signInWithSteam}
            disabled={busy !== null}
            className="flex items-center gap-2 rounded-full bg-brand px-6 py-3 text-sm font-extrabold hover:bg-brand-hover disabled:opacity-50"
          >
            {busy === "steam" && <Loader2 className="w-4 h-4 animate-spin" />}
            Sign in through Steam
          </button>
          <button
            onClick={() => connect("demo", "demo")}
            disabled={busy !== null}
            className="flex items-center gap-2 rounded-full bg-white px-6 py-3 text-sm font-extrabold text-ink hover:bg-white/85 disabled:opacity-50"
          >
            {busy === "demo" ? <Loader2 className="w-4 h-4 animate-spin" /> : <Play className="w-4 h-4 fill-current" />}
            Try the demo
          </button>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (steamId.trim()) connect(steamId.trim(), "id");
            else setErrorMsg("Enter a Steam ID, profile link or vanity name.");
          }}
          className="mt-8"
        >
          <label htmlFor="steam-id-input" className="block text-sm font-bold">
            Or look up a public profile as a guest
          </label>
          <div className="mt-2 flex gap-2 rounded-full bg-raised p-1.5">
            <input
              id="steam-id-input"
              type="text"
              value={steamId}
              onChange={(e) => setSteamId(e.target.value)}
              placeholder="Steam ID, profile link or name"
              className="min-w-0 flex-1 bg-transparent px-4 text-sm placeholder:text-dim"
            />
            <button
              type="submit"
              disabled={busy !== null}
              className="flex items-center gap-2 rounded-full bg-line px-5 py-2 text-sm font-bold hover:bg-brand disabled:opacity-50"
            >
              {busy === "id" && <Loader2 className="w-4 h-4 animate-spin" />}
              Look up
            </button>
          </div>
        </form>

        {errorMsg && (
          <p role="alert" className="mt-4 flex items-start gap-2 rounded-xl bg-red-950/60 p-3 text-sm text-red-200">
            <AlertCircle className="mt-0.5 w-4 h-4 shrink-0 text-red-400" /> {errorMsg}
          </p>
        )}
      </div>

      <div aria-hidden="true" className="grid h-[360px] grid-cols-3 gap-3 overflow-hidden rounded-2xl lg:h-[560px]">
        {COVER_COLUMNS.map((column, i) => (
          <div key={i} className={`flex flex-col gap-3 ${i === 1 ? "-mt-24" : "-mt-6"}`}>
            {column.map((appId) => (
              <SteamImage
                key={appId}
                appId={appId}
                artworkType="library"
                loading="eager"
                alt=""
                className="aspect-[2/3] w-full rounded-2xl bg-surface object-cover"
              />
            ))}
          </div>
        ))}
      </div>
    </section>
  );
}
