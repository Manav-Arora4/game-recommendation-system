import { useState } from "react";
import { Cpu, Database, BarChart2, Sparkles, CheckCircle, Loader2, AlertCircle } from "lucide-react";
import { connectSteamId, getSteamLoginUrl } from "../services/api";

type AuthStep =
  | "sign-in"
  | "syncing-profile"
  | "syncing-library"
  | "building-profile"
  | "generating"
  | "done";

const syncSteps: { id: AuthStep; label: string; icon: React.ReactNode }[] = [
  { id: "syncing-profile", label: "Retrieving Steam profile", icon: <Database className="w-5 h-5" /> },
  { id: "syncing-library", label: "Syncing owned games & playtime", icon: <Database className="w-5 h-5" /> },
  { id: "building-profile", label: "Building recommendation profile", icon: <BarChart2 className="w-5 h-5" /> },
  { id: "generating", label: "Generating personalized recommendations", icon: <Cpu className="w-5 h-5" /> },
];

interface OnboardingPanelProps {
  onComplete: () => void;
}

export function OnboardingPanel({ onComplete }: OnboardingPanelProps) {
  const [step, setStep] = useState<AuthStep>("sign-in");
  const [completedSteps, setCompletedSteps] = useState<Set<AuthStep>>(new Set());
  const [currentProcessing, setCurrentProcessing] = useState<AuthStep | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [connecting, setConnecting] = useState(false);

  const handleSignIn = async () => {
    try {
      const url = await getSteamLoginUrl();
      if (url) {
        window.location.href = url;
        return;
      }
    } catch (e) {
      console.warn("Backend auth offline or error:", e);
    }

    // Fallback demo sync animation
    setStep("syncing-profile");
    let i = 0;
    const steps: AuthStep[] = ["syncing-profile", "syncing-library", "building-profile", "generating"];

    const runStep = (index: number) => {
      if (index >= steps.length) {
        setCurrentProcessing(null);
        setStep("done");
        return;
      }
      const s = steps[index];
      setCurrentProcessing(s);
      setTimeout(() => {
        setCompletedSteps((prev) => new Set(prev).add(s));
        runStep(index + 1);
      }, 1000);
    };

    runStep(i);
  };

  if (step === "sign-in") {
    return (
      <div className="bg-gradient-to-br from-[#1a1d29] to-[#16181f] rounded-lg p-10 max-w-2xl mx-auto border border-blue-500/20 shadow-2xl text-center">
        <div className="inline-flex items-center justify-center w-20 h-20 bg-blue-600/20 rounded-full border border-blue-500/30 mb-6">
          <Cpu className="w-10 h-10 text-blue-400" />
        </div>
        <h1 className="text-4xl mb-3">Welcome to Recommendation btw</h1>
        <p className="text-gray-400 text-lg mb-8 max-w-md mx-auto">
          Connect your Steam account to receive personalized game recommendations powered by AI.
        </p>

        {errorMsg && (
          <div className="max-w-md mx-auto mb-6 bg-red-900/40 border border-red-500/50 rounded-lg p-3 flex items-center gap-2 text-red-200 text-xs text-left">
            <AlertCircle className="w-4 h-4 text-red-400 flex-shrink-0" />
            <span>{errorMsg}</span>
          </div>
        )}

        {/* Steam ID Direct Input or OpenID / Recruiter Demo */}
        <div className="space-y-4 max-w-md mx-auto mb-8">
          <div className="flex gap-2">
            <input
              type="text"
              id="steam-id-input"
              placeholder="Enter Steam ID64, profile link, or vanity (e.g. totembtw or demo)..."
              className="bg-[#2a2d3a] border border-gray-700 text-white rounded px-4 py-3 flex-1 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              disabled={connecting}
              onClick={async () => {
                const val = (document.getElementById("steam-id-input") as HTMLInputElement)?.value.trim();
                if (!val) {
                  setErrorMsg("Please enter your Steam ID, profile link, vanity username, or 'demo'.");
                  return;
                }
                setErrorMsg(null);
                setConnecting(true);
                try {
                  const data = await connectSteamId(val);
                  if (data?.access_token) {
                    localStorage.setItem("steam_jwt_token", data.access_token);
                    localStorage.setItem("steam_user_id", val);
                    onComplete();
                  } else {
                    setErrorMsg("Failed to connect. Backend returned invalid response.");
                  }
                } catch (e: any) {
                  setErrorMsg(
                    e.message || "Failed to connect to backend server."
                  );
                } finally {
                  setConnecting(false);
                }
              }}
              className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white px-5 py-3 rounded text-sm font-semibold transition-colors whitespace-nowrap flex items-center gap-2"
            >
              {connecting ? <Loader2 className="w-4 h-4 animate-spin" /> : "Connect"}
            </button>
          </div>

          <div className="flex items-center gap-3 my-2 text-xs text-gray-500">
            <div className="h-px bg-gray-800 flex-1" />
            <span>OR LOGIN VIA</span>
            <div className="h-px bg-gray-800 flex-1" />
          </div>

          <div className="flex flex-col gap-3">
            <button
              onClick={handleSignIn}
              className="w-full inline-flex items-center justify-center gap-2 bg-[#1b2838] hover:bg-[#2a475e] border border-[#4c6b8a] text-white px-8 py-3.5 rounded-lg text-base font-semibold transition-all hover:shadow-lg hover:shadow-blue-900/30"
            >
              <svg className="w-5 h-5" viewBox="0 0 24 24" fill="currentColor">
                <path d="M11.979 0C5.678 0 .511 4.86.022 11.037l6.432 2.658c.545-.371 1.203-.59 1.912-.59.063 0 .125.004.188.006l2.861-4.142V8.91c0-2.495 2.028-4.524 4.524-4.524 2.494 0 4.524 2.029 4.524 4.524s-2.03 4.525-4.524 4.525h-.105l-4.076 2.911c0 .052.004.105.004.159 0 1.875-1.515 3.396-3.39 3.396-1.635 0-3.016-1.173-3.331-2.727L.436 15.27C1.862 20.307 6.486 24 11.979 24c6.627 0 11.999-5.373 11.999-12S18.606 0 11.979 0zM7.54 18.21l-1.473-.61c.262.543.714.999 1.314 1.25 1.297.539 2.793-.076 3.332-1.375.263-.63.264-1.319.005-1.949s-.75-1.121-1.377-1.383c-.624-.26-1.29-.249-1.878-.03l1.523.63c.956.4 1.409 1.5 1.009 2.455-.397.957-1.497 1.41-2.455 1.012H7.54zm11.415-9.303c0-1.662-1.353-3.015-3.015-3.015-1.665 0-3.015 1.353-3.015 3.015 0 1.665 1.35 3.015 3.015 3.015 1.663 0 3.015-1.35 3.015-3.015zm-5.273-.005c0-1.252 1.013-2.266 2.265-2.266 1.249 0 2.266 1.014 2.266 2.266 0 1.251-1.017 2.265-2.266 2.265-1.252 0-2.265-1.014-2.265-2.265z" />
              </svg>
              Sign in via Steam OpenID
            </button>

            {/* Recruiter / Guest Demo Button */}
            <button
              disabled={connecting}
              onClick={async () => {
                setErrorMsg(null);
                setConnecting(true);
                try {
                  const data = await connectSteamId("demo");
                  if (data?.access_token) {
                    localStorage.setItem("steam_jwt_token", data.access_token);
                    localStorage.setItem("steam_user_id", "demo");
                    onComplete();
                  } else {
                    setErrorMsg("Failed to connect demo account.");
                  }
                } catch (e: any) {
                  setErrorMsg(e.message || "Failed to connect demo account.");
                } finally {
                  setConnecting(false);
                }
              }}
              className="w-full inline-flex items-center justify-center gap-2 bg-gradient-to-r from-purple-600 to-blue-600 hover:from-purple-500 hover:to-blue-500 border border-purple-400/30 text-white px-6 py-3.5 rounded-lg text-sm font-semibold transition-all shadow-lg shadow-purple-900/20"
            >
              {connecting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-yellow-300" />}
              🎮 Try Demo Account (Instant Access)
            </button>

            {/* Explanatory Note for Recruiters & Guests */}
            <p className="text-xs text-purple-300/90 bg-purple-950/40 border border-purple-500/30 rounded-lg p-3 text-center leading-relaxed">
              <span className="font-semibold text-purple-200">💡 Recruiter / Guest Note:</span> Don&apos;t have a Steam account? Click the demo button above to instantly explore all personalized ML recommendations, interactive insights, and library features with a pre-configured profile!
            </p>
          </div>
        </div>

        <div className="flex items-center justify-center gap-6 text-sm text-gray-500">
          <span className="flex items-center gap-1.5"><Cpu className="w-4 h-4 text-blue-500" /> AI-Powered</span>
          <span className="flex items-center gap-1.5"><Database className="w-4 h-4 text-blue-500" /> Steam Integration</span>
          <span className="flex items-center gap-1.5"><BarChart2 className="w-4 h-4 text-blue-500" /> Hybrid ML Engine</span>
        </div>
      </div>
    );
  }

  if (step === "done") {
    return (
      <div className="bg-gradient-to-br from-[#1a1d29] to-[#16181f] rounded-lg p-10 max-w-2xl mx-auto border border-green-500/20 shadow-2xl text-center">
        <div className="inline-flex items-center justify-center w-20 h-20 bg-green-600/20 rounded-full border border-green-500/30 mb-6">
          <Sparkles className="w-10 h-10 text-green-400" />
        </div>
        <h2 className="text-3xl mb-3">Your Recommendations Are Ready</h2>
        <p className="text-gray-400 mb-8">
          We analyzed your Steam library and found games you&apos;ll love.
        </p>
        <button
          onClick={onComplete}
          className="bg-blue-600 hover:bg-blue-700 px-10 py-4 rounded-lg text-lg transition-colors"
        >
          Explore Your Recommendations
        </button>
      </div>
    );
  }

  return (
    <div className="bg-gradient-to-br from-[#1a1d29] to-[#16181f] rounded-lg p-10 max-w-2xl mx-auto border border-blue-500/20 shadow-2xl">
      <div className="text-center mb-8">
        <div className="inline-flex items-center gap-2 bg-blue-600/20 border border-blue-500/30 rounded-full px-4 py-2 mb-4">
          <Loader2 className="w-4 h-4 text-blue-400 animate-spin" />
          <span className="text-sm text-blue-400">Connecting to Steam</span>
        </div>
        <h2 className="text-2xl mb-2">Building your profile...</h2>
        <p className="text-gray-400 text-sm">This only takes a moment</p>
      </div>

      <div className="space-y-4">
        {syncSteps.map((s) => {
          const isDone = completedSteps.has(s.id);
          const isActive = currentProcessing === s.id;
          return (
            <div
              key={s.id}
              className={`flex items-center gap-4 p-4 rounded-lg transition-all ${
                isDone ? "bg-green-900/20 border border-green-500/20" :
                isActive ? "bg-blue-900/20 border border-blue-500/30" :
                "bg-[#0e1015] border border-[#2a2d3a] opacity-50"
              }`}
            >
              <div className={`flex-shrink-0 ${isDone ? "text-green-400" : isActive ? "text-blue-400" : "text-gray-600"}`}>
                {isDone ? <CheckCircle className="w-5 h-5" /> : isActive ? <Loader2 className="w-5 h-5 animate-spin" /> : s.icon}
              </div>
              <span className={`text-sm ${isDone ? "text-green-300" : isActive ? "text-white" : "text-gray-500"}`}>
                {s.label}
              </span>
            </div>
          );
        })}
      </div>

      <div className="mt-6">
        <div className="h-1 bg-[#2a2d3a] rounded-full overflow-hidden">
          <div
            className="h-full bg-gradient-to-r from-blue-500 to-purple-500 transition-all duration-500"
            style={{ width: `${(completedSteps.size / syncSteps.length) * 100}%` }}
          />
        </div>
      </div>
    </div>
  );
}
