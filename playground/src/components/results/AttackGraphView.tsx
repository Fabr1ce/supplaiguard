import { useMemo, useState } from "react";
import { Network } from "lucide-react";
import type { Results } from "../../types/execution";
import { buildAttackGraph, type Column, type GraphNode } from "../../services/attackGraph";
import { extractSection } from "../../services/triageSections";

const COLUMNS: { key: Column; title: string }[] = [
  { key: "entry", title: "Entry point" },
  { key: "agent", title: "Agent" },
  { key: "reach", title: "Tool, MCP server or dependency" },
  { key: "impact", title: "What it allows" },
];
const W = 1000, COL_W = 200, NODE_H = 52, GAP = 16, TOP = 40;
const colX = (i: number) => 20 + i * ((W - 40 - COL_W) / 3);
const KIND_COLOR: Record<string, string> = {
  skill: "#ff9f43", repo: "#a9a2bd", app: "#a9a2bd", agent: "#a265ff", tool: "#ff7a59", mcp: "#a265ff",
  dependency: "#fbbf24", impact: "#ff7a59",
};

/** Plain-text labels only: component names come from scanned repositories and are rendered as SVG text, never HTML. */
export default function AttackGraphView({ r }: { r: Results }) {
  const paths = r.triage.text ? extractSection(r.triage.text, "attackPaths") : null;
  const g = useMemo(() => buildAttackGraph(r.findings, paths), [r.findings, paths]);
  const [focus, setFocus] = useState<string | null>(null);
  if (!g.nodes.length) return null;

  const pos = new Map<string, { x: number; y: number; n: GraphNode }>();
  let height = 0;
  COLUMNS.forEach((c, i) => {
    const col = g.nodes.filter((n) => n.column === c.key);
    col.forEach((n, j) => pos.set(n.id, { x: colX(i), y: TOP + j * (NODE_H + GAP), n }));
    height = Math.max(height, TOP + col.length * (NODE_H + GAP));
  });
  const H = Math.max(height + 10, 160);
  const related = (id: string) => !focus || id === focus || g.edges.some((e) => (e.from === focus && e.to === id) || (e.to === focus && e.from === id));
  const short = (s: string, n = 26) => (s.length > n ? s.slice(0, n - 1) + "…" : s);

  return (
    <section className="glass border border-purple/40 p-5" aria-labelledby="ag">
      <h2 id="ag" className="flex items-center gap-2 text-lg font-semibold"><Network className="h-5 w-5 text-purple" aria-hidden /> Attack paths</h2>
      <p className="mt-1 text-sm text-mute">
        How the findings connect: what an attacker controls, which agent acts on it, what that agent can reach, and what that allows.
        Built from the scanner's findings. {g.citedIds.length ? <>Paths <span className="font-semibold text-purple">in purple</span> are the ones Kiro's analysis names ({g.citedIds.join(", ")}).</> : "Kiro's analysis named no finding ids for this run."}
        {" "}Select a box to focus on its connections.
      </p>
      <div className="mt-3 overflow-x-auto">
        <svg viewBox={`0 0 ${W} ${H}`} className="min-w-[760px] w-full" role="img" aria-label={`Attack graph with ${g.nodes.length} components and ${g.edges.length} connections`}>
          <defs>
            <marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#a9a2bd" /></marker>
            <marker id="ahc" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z" fill="#a265ff" /></marker>
          </defs>
          {COLUMNS.map((c, i) => <text key={c.key} x={colX(i) + COL_W / 2} y={18} textAnchor="middle" fontSize="12" fontWeight="700" fill="#a9a2bd">{c.title}</text>)}
          {g.edges.map((e) => {
            const a = pos.get(e.from), b = pos.get(e.to);
            if (!a || !b) return null;
            const forward = b.x > a.x;
            const x1 = forward ? a.x + COL_W : a.x + COL_W / 2, y1 = forward ? a.y + NODE_H / 2 : a.y + NODE_H;
            const x2 = forward ? b.x : b.x + COL_W / 2, y2 = forward ? b.y + NODE_H / 2 : b.y;
            const mx = (x1 + x2) / 2;
            const d = forward ? `M${x1} ${y1} C${mx} ${y1} ${mx} ${y2} ${x2} ${y2}` : `M${x1} ${y1} C${x1} ${y1 + 40} ${x2} ${y2 - 40} ${x2} ${y2}`;
            const on = !focus || e.from === focus || e.to === focus;
            return (
              <path key={`${e.from}-${e.to}`} d={d} fill="none" stroke={e.cited ? "#a265ff" : "#a9a2bd"} strokeWidth={e.cited ? 2.6 : 1.4}
                strokeOpacity={on ? (e.cited ? 0.95 : 0.55) : 0.08} strokeDasharray={forward ? undefined : "4 4"} markerEnd={`url(#${e.cited ? "ahc" : "ah"})`}>
                <title>{[e.label, e.findings.join(", ")].filter(Boolean).join(": ")}</title>
              </path>
            );
          })}
          {[...pos.values()].map(({ x, y, n }) => {
            const on = related(n.id);
            return (
              <g key={n.id} transform={`translate(${x} ${y})`} opacity={on ? 1 : 0.2} className="cursor-pointer" tabIndex={0} role="button"
                aria-label={`${n.label}${n.findings.length ? `, findings ${n.findings.join(", ")}` : ""}`}
                onClick={() => setFocus(focus === n.id ? null : n.id)} onKeyDown={(ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); setFocus(focus === n.id ? null : n.id); } }}>
                <rect width={COL_W} height={NODE_H} rx="10" fill={n.cited ? "#2a1846" : "#1a1326"} stroke={n.cited ? "#a265ff" : KIND_COLOR[n.kind]} strokeWidth={n.cited ? 2.4 : 1.4} />
                <text x={12} y={21} fontSize="13" fontWeight="700" fill="#ece8f5">{short(n.label)}</text>
                <text x={12} y={39} fontSize="11" fill="#a9a2bd">{short([n.sub, n.findings.length ? n.findings.join(", ") : ""].filter(Boolean).join(" · "), 32)}</text>
                <title>{[n.label, n.sub, n.findings.join(", "), n.severity].filter(Boolean).join(" · ")}</title>
              </g>
            );
          })}
        </svg>
      </div>
      <p className="mt-2 text-xs text-mute">MCP servers and skills in a repository reach every agent run there, because Kiro loads them for the whole workspace. Dashed lines lead back to code a shell can run.</p>
    </section>
  );
}
