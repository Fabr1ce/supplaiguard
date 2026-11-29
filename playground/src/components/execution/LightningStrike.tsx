import { useEffect, useState } from "react";
import { STRIKE_EVENT, STRIKE_TOTAL_MS } from "../../services/strike";

/**
 * Full-screen lightning for a button press: a white-violet flash and several large forked bolts that
 * draw in and fade. Decorative only (aria-hidden, no pointer events). Under prefers-reduced-motion
 * nothing is rendered. At most two flashes per strike, and a new press during a strike is ignored,
 * so the page never flashes more than 3 times per second.
 */
export default function LightningStrike() {
  const [id, setId] = useState<number | null>(null);

  useEffect(() => {
    let busy = false;
    let n = 0;
    let t: ReturnType<typeof setTimeout>;
    const on = () => {
      if (busy || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
      busy = true;
      setId(++n);
      t = setTimeout(() => { busy = false; setId(null); }, STRIKE_TOTAL_MS);
    };
    window.addEventListener(STRIKE_EVENT, on);
    return () => { window.removeEventListener(STRIKE_EVENT, on); clearTimeout(t); };
  }, []);

  if (id === null) return null;
  return (
    <div key={id} aria-hidden data-strike className="pointer-events-none fixed inset-0 z-40 overflow-hidden">
      <div className="strike-flash absolute inset-0" />
      <svg className="absolute inset-0 h-full w-full" viewBox="0 0 100 100" preserveAspectRatio="none" fill="none" strokeLinecap="round" strokeLinejoin="round">
        <g className="strike-bolt" stroke="#c9a6ff" strokeWidth="5" style={{ filter: "drop-shadow(0 0 8px #a265ff)" }}>
          <path vectorEffect="non-scaling-stroke" pathLength={1} d="M30 0 L26 14 L34 24 L24 40 L31 50 L19 72 L24 100" />
          <path vectorEffect="non-scaling-stroke" pathLength={1} d="M34 24 L46 33 L43 46 L52 58" />
        </g>
        <g className="strike-bolt" stroke="#b8f08f" strokeWidth="4" style={{ animationDelay: "60ms", filter: "drop-shadow(0 0 8px #8fd36b)" }}>
          <path vectorEffect="non-scaling-stroke" pathLength={1} d="M72 0 L76 12 L67 25 L75 37 L66 52 L73 66 L64 100" />
          <path vectorEffect="non-scaling-stroke" pathLength={1} d="M67 25 L57 31 L59 42" />
        </g>
        <g className="strike-bolt" stroke="#ffffff" strokeWidth="3" style={{ animationDelay: "120ms", filter: "drop-shadow(0 0 6px #fff)" }}>
          <path vectorEffect="non-scaling-stroke" pathLength={1} d="M50 0 L47 10 L54 20 L48 33 L53 45 L47 60 L51 100" />
        </g>
      </svg>
    </div>
  );
}
