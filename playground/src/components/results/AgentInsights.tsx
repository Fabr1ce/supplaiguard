import { Route, Sparkles } from "lucide-react";
import type { Results } from "../../types/execution";
import { extractSection, type SectionKey } from "../../services/triageSections";

const CARDS: { key: SectionKey; title: string; why: string }[] = [
  { key: "attackPaths", title: "Attack paths", why: "A scanner lists findings one at a time. Kiro reads across files and shows how they chain into a way in." },
  { key: "dependencyUse", title: "Is the vulnerable code reachable?", why: "A scanner reports every advisory. Kiro checks whether the code imports or calls the package." },
  { key: "topFixes", title: "What to fix first", why: "Kiro orders the fixes and marks the ones that need a person's approval." },
];

/** What Kiro added on top of the scanner. Agent text is untrusted and rendered as plain text only. */
export default function AgentInsights({ r }: { r: Results }) {
  const found = CARDS.map((c) => ({ ...c, text: r.triage.text ? extractSection(r.triage.text, c.key) : null }));
  const any = found.some((f) => f.text);
  return (
    <section className="glass border border-purple/40 p-5" aria-labelledby="ai">
      <h2 id="ai" className="flex items-center gap-2 text-lg font-semibold"><Sparkles className="h-5 w-5 text-purple" aria-hidden /> Where Kiro went beyond the scanner</h2>
      {!any && <p className="mt-2 text-sm text-mute">{r.triage.text ? "The agent's notes have no attack-path or priority sections for this run. Read them in full below." : "The agent did not run or saved no notes for this run, so there is no analysis beyond the scanner's findings."}</p>}
      <div className="mt-3 space-y-4">
        {found.filter((f) => f.text).map((f) => (
          <div key={f.key} className={f.key === "attackPaths" ? "rounded-xl border border-purple/50 bg-purple/10 p-4" : "p-1"}>
            <h3 className="flex items-center gap-2 font-semibold">{f.key === "attackPaths" && <Route className="h-4 w-4 text-purple" aria-hidden />}{f.title}</h3>
            <p className="text-xs text-mute">{f.why}</p>
            <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap break-words font-mono text-xs leading-relaxed">{f.text}</pre>
          </div>
        ))}
      </div>
      {any && <p className="mt-3 text-xs text-mute">Generated text. Check it against the scanner findings.</p>}
    </section>
  );
}
