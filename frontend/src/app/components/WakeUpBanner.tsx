import { useEffect, useState, useSyncExternalStore } from "react";
import { getBackendStatus, getWakeStartedAt, retryBackend, subscribeBackendStatus } from "../services/api";

/**
 * Shown while the free Render server wakes up (about a minute after 15 idle minutes),
 * so a sleeping server looks like loading instead of a broken site.
 */
export function WakeUpBanner() {
  const status = useSyncExternalStore(subscribeBackendStatus, getBackendStatus);
  const [seconds, setSeconds] = useState(0);

  useEffect(() => {
    if (status !== "waking") return;
    const tick = () => setSeconds(Math.round((Date.now() - getWakeStartedAt()) / 1000));
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [status]);

  if (status !== "waking" && status !== "down") return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-4 left-1/2 z-[60] w-[min(92vw,40rem)] -translate-x-1/2 rounded-lg border border-blue-500/40 bg-[#1b2a3f] text-sm text-blue-100 shadow-lg shadow-black/40"
    >
      <div className="flex items-center justify-center gap-3 px-4 py-2.5 text-center">
        {status === "waking" ? (
          <>
            <svg className="animate-spin w-4 h-4 shrink-0 text-blue-300" fill="none" viewBox="0 0 24 24" aria-hidden="true">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
            </svg>
            <span>
              Waking up the server — this takes about a minute after it's been idle.
              <span className="text-blue-300/80"> {seconds}s</span>
            </span>
          </>
        ) : (
          <>
            <span>The server didn't wake up in time.</span>
            <button
              type="button"
              onClick={() => retryBackend()}
              className="rounded-md bg-blue-500 px-3 py-1 font-medium text-white hover:bg-blue-400"
            >
              Try again
            </button>
          </>
        )}
      </div>
    </div>
  );
}
