import { useEffect, useState } from "react";
import { AlertCircle, Library, Lightbulb, Loader2, Play, Sparkles } from "lucide-react";
import { SteamImage } from "./SteamImage";
import { motion } from "motion/react";
import { rise, stagger, trackMouse } from "./fx";
import { connectSteamId, getSteamLoginUrl } from "../services/api";

interface OnboardingPanelProps {
  onComplete: () => void;
}

// Well-known games used as artwork on the landing page
const BANNERS = [1245620, 1174180, 1086940, 292030];
const COVERS = [
  { id: 620, title: "Portal 2" },
  { id: 1145360, title: "Hades" },
  { id: 367520, title: "Hollow Knight" },
  { id: 413150, title: "Stardew Valley" },
  { id: 1091500, title: "Cyberpunk 2077" },
  { id: 1086940, title: "Baldur's Gate 3" },
];

const STEPS = [
  { Icon: Library, title: "Sync your library", desc: "Your games and playtime become a taste profile." },
  { Icon: Sparkles, title: "Get new games", desc: "Picks are matched to what you actually play." },
  { Icon: Lightbulb, title: "See why", desc: "Every recommendation comes with a reason." },
];

export function OnboardingPanel({ onComplete }: OnboardingPanelProps) {
  const [steamId, setSteamId] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState<"id" | "demo" | "steam" | null>(null);
  const [banner, setBanner] = useState(0);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = setInterval(() => setBanner((b) => (b + 1) % BANNERS.length), 6000);
    return () => clearInterval(timer);
  }, []);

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
    <div className="space-y-5">
      <section className="relative flex min-h-[460px] items-end overflow-hidden rounded-2xl bg-surface lg:min-h-[520px]">
        {BANNERS.map((appId, i) => (
          <SteamImage
            key={appId}
            appId={appId}
            artworkType="hero"
            loading="eager"
            alt=""
            className={`absolute inset-x-0 top-0 w-full aspect-[1920/620] object-contain [mask-image:linear-gradient(to_bottom,black_80%,transparent)] transition-opacity duration-[1500ms] ${
              i === banner ? "opacity-100" : "opacity-0"
            }`}
          />
        ))}
        <div className="absolute inset-0 bg-gradient-to-r from-ink/95 via-ink/60 to-transparent" />
        <div className="absolute inset-0 bg-gradient-to-t from-ink/80 via-transparent to-transparent" />

        <div className="relative w-full max-w-2xl p-6 sm:p-10">
          <motion.h1
            variants={stagger}
            initial="hidden"
            animate="show"
            aria-label="Find your next favourite game"
            className="font-display uppercase text-5xl leading-[1.02] text-balance sm:text-6xl xl:text-7xl"
          >
            {"Find your next favourite game".split(" ").map((word) => (
              <motion.span key={word} variants={rise} aria-hidden="true" className="inline-block mr-[0.22em]">
                {word}
              </motion.span>
            ))}
          </motion.h1>
          <p className="mt-4 max-w-md text-base text-white/85">
            Machine learning compares games by their descriptions and tags, then matches them to your Steam library and playtime.
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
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
            className="mt-6 max-w-md"
          >
            <label htmlFor="steam-id-input" className="block text-sm font-bold">
              Or look up a public profile as a guest
            </label>
            <div className="mt-2 flex gap-2 rounded-full bg-ink/90 p-1.5">
              <input
                id="steam-id-input"
                type="text"
                value={steamId}
                onChange={(e) => setSteamId(e.target.value)}
                placeholder="Steam ID, profile link or name"
                className="min-w-0 flex-1 rounded-full bg-transparent px-4 text-sm placeholder:text-dim"
              />
              <button
                type="submit"
                disabled={busy !== null}
                className="flex items-center gap-2 rounded-full bg-raised px-5 py-2 text-sm font-bold hover:bg-brand disabled:opacity-50"
              >
                {busy === "id" && <Loader2 className="w-4 h-4 animate-spin" />}
                Look up
              </button>
            </div>
          </form>

          {errorMsg && (
            <p role="alert" className="mt-4 flex max-w-md items-start gap-2 rounded-xl bg-red-950/90 p-3 text-sm text-red-200">
              <AlertCircle className="mt-0.5 w-4 h-4 shrink-0 text-red-400" /> {errorMsg}
            </p>
          )}
        </div>
      </section>

      <motion.ul variants={stagger} initial="hidden" whileInView="show" viewport={{ once: true }} className="grid gap-3 md:grid-cols-3">
        {STEPS.map(({ Icon, title, desc }) => (
          <motion.li
            key={title}
            variants={rise}
            whileHover={{ y: -4 }}
            onMouseMove={trackMouse}
            className="spotlight flex items-start gap-4 rounded-2xl bg-surface p-5"
          >
            <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-raised">
              <Icon className="w-5 h-5 text-brand-bright" />
            </span>
            <div>
              <h2 className="text-base font-bold">{title}</h2>
              <p className="text-sm text-dim">{desc}</p>
            </div>
          </motion.li>
        ))}
      </motion.ul>

      {/* The row is doubled so the scroll loops without a gap */}
      <div className="overflow-hidden rounded-2xl">
        <ul className="marquee">
          {[...COVERS, ...COVERS].map(({ id, title }, i) => (
            <li
              key={`${id}-${i}`}
              aria-hidden={i >= COVERS.length}
              onMouseMove={trackMouse}
              className="spotlight aspect-[2/3] w-36 shrink-0 overflow-hidden rounded-2xl bg-surface sm:w-48"
            >
              <SteamImage appId={id} artworkType="library" loading="eager" alt={title} className="h-full w-full object-contain" />
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
