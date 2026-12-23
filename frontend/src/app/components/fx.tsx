// Small motion effects shared across screens (Magic UI style, built here).
import { animate, motion, useReducedMotion, useScroll, useSpring } from "motion/react";
import { useEffect, useState, type MouseEvent } from "react";

const EASE = [0.22, 1, 0.36, 1] as const;

/** Parent and child variants for a staggered entrance. */
export const stagger = { hidden: {}, show: { transition: { staggerChildren: 0.06 } } };
export const rise = {
  hidden: { opacity: 0.15, y: 18 },
  show: { opacity: 1, y: 0, transition: { duration: 0.45, ease: EASE } },
};

/** Put on any element with the `spotlight` class so its lit edge follows the mouse. */
export function trackMouse(e: MouseEvent<HTMLElement>) {
  const el = e.currentTarget;
  const box = el.getBoundingClientRect();
  el.style.setProperty("--mx", `${e.clientX - box.left}px`);
  el.style.setProperty("--my", `${e.clientY - box.top}px`);
}

export function NumberTicker({ value, decimals = 0, suffix = "" }: { value: number; decimals?: number; suffix?: string }) {
  const still = useReducedMotion();
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (still) return setShown(value);
    const run = animate(0, value, { duration: 1.1, ease: EASE, onUpdate: setShown });
    return () => run.stop();
  }, [value, still]);

  return (
    <span className="tabular-nums">
      {shown.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}
      {suffix}
    </span>
  );
}

export function ProgressRing({ value, size = 56 }: { value: number; size?: number }) {
  const share = Math.max(0, Math.min(100, value)) / 100;
  return (
    <span
      role="img"
      aria-label={`${value}% match`}
      className="relative grid shrink-0 place-items-center rounded-full bg-ink/85"
      style={{ width: size, height: size }}
    >
      <svg viewBox="0 0 36 36" className="absolute inset-0 -rotate-90" aria-hidden="true">
        <circle cx="18" cy="18" r="15.5" fill="none" stroke="var(--color-line)" strokeWidth="3" />
        <motion.circle
          cx="18"
          cy="18"
          r="15.5"
          fill="none"
          stroke="var(--color-brand-bright)"
          strokeWidth="3"
          strokeLinecap="round"
          initial={{ pathLength: 0 }}
          animate={{ pathLength: share }}
          transition={{ duration: 1, ease: EASE }}
        />
      </svg>
      <span className="text-xs font-extrabold">
        <NumberTicker value={value} suffix="%" />
      </span>
    </span>
  );
}

/** Thin bar along the top that fills as the page scrolls. */
export function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 140, damping: 28 });
  return <motion.div aria-hidden="true" style={{ scaleX }} className="fixed inset-x-0 top-0 z-[70] h-0.5 origin-left bg-brand-bright" />;
}

export function CardSkeletons({ count = 8 }: { count?: number }) {
  return (
    <div role="status" aria-label="Finding your games" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className="shimmer h-72 rounded-2xl" />
      ))}
    </div>
  );
}
