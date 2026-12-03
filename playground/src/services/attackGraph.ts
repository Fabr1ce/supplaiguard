import type { ResultFinding } from "../types/execution";

/**
 * Attack graph for the Results page, built ONLY from the scanner's findings (deterministic, nothing invented).
 * Columns: what an attacker controls (entry) -> the agents that act on it -> the tools, MCP servers and dependencies
 * they reach -> what that allows (impact). Workspace MCP servers and skills reach every agent in the workspace, because
 * Kiro loads them for any agent run there; that is why those edges exist even when the config names no agent.
 * Finding ids that Kiro cites in its "Attack paths" section are marked `cited`, so the picture shows Kiro's reasoning.
 */
export type Column = "entry" | "agent" | "reach" | "impact";
export type Kind = "skill" | "repo" | "app" | "agent" | "tool" | "mcp" | "dependency" | "impact";

export interface GraphNode { id: string; label: string; sub?: string; column: Column; kind: Kind; findings: string[]; cited: boolean; severity: string }
export interface GraphEdge { from: string; to: string; label?: string; findings: string[]; cited: boolean }
export interface AttackGraph { nodes: GraphNode[]; edges: GraphEdge[]; citedIds: string[] }

const SEV_RANK: Record<string, number> = { critical: 4, high: 3, medium: 2, low: 1 };
const worst = (a: string, b: string) => ((SEV_RANK[b] ?? 0) > (SEV_RANK[a] ?? 0) ? b : a);

const IMPACT: Record<string, { id: string; label: string }> = {
  shell: { id: "impact:command", label: "Runs any command" },
  write: { id: "impact:files", label: "Rewrites code and configs" },
  autoApprove: { id: "impact:noprompt", label: "Tools run unprompted" },
  remoteCode: { id: "impact:rce", label: "Runs code from the web" },
  secret: { id: "impact:secret", label: "Secrets exposed" },
  exfil: { id: "impact:exfil", label: "Data sent outside" },
  cve: { id: "impact:cve", label: "Known CVE shipped" },
  injection: { id: "impact:override", label: "Instructions overridden" },
};

// What each rule means for the graph: from which kind of node, to which impact.
const MCP_IMPACT: Record<string, keyof typeof IMPACT> = {
  "MCP-001": "autoApprove", "MCP-002": "autoApprove", "MCP-003": "remoteCode", "MCP-004": "exfil", "MCP-005": "secret",
};
const SKL_IMPACT: Record<string, keyof typeof IMPACT> = {
  "SKL-001": "exfil", "SKL-002": "injection", "SKL-003": "remoteCode", "SKL-004": "secret", "SKL-005": "injection",
};
// A skill only instructs the agent. Sending data out or running a downloaded script needs a shell, so when an agent
// has an unrestricted shell the path is drawn through it: skill -> agent -> shell -> impact.
const SKL_VIA_SHELL = new Set(["SKL-001", "SKL-003"]);

/** Finding ids (SG-001 style) named in Kiro's attack-path text. */
export function citedFindingIds(attackPathsText: string | null | undefined): Set<string> {
  return new Set((attackPathsText ?? "").match(/\bSG-\d{1,4}\b/g) ?? []);
}

export function buildAttackGraph(findings: ResultFinding[], attackPathsText?: string | null): AttackGraph {
  const cited = citedFindingIds(attackPathsText);
  const nodes = new Map<string, GraphNode>();
  const edges = new Map<string, GraphEdge>();
  const node = (id: string, label: string, column: Column, kind: Kind, sub?: string) => {
    if (!nodes.has(id)) nodes.set(id, { id, label, sub, column, kind, findings: [], cited: false, severity: "" });
    return nodes.get(id)!;
  };
  const mark = (n: GraphNode, f?: ResultFinding) => {
    if (!f) return;
    if (!n.findings.includes(f.id)) n.findings.push(f.id);
    n.severity = worst(n.severity, f.severity);
    if (cited.has(f.id)) n.cited = true;
  };
  const edge = (from: string, to: string, f?: ResultFinding, label?: string) => {
    const k = `${from}->${to}`;
    if (!edges.has(k)) edges.set(k, { from, to, label, findings: [], cited: false });
    const e = edges.get(k)!;
    if (f && !e.findings.includes(f.id)) e.findings.push(f.id);
    if (f && cited.has(f.id)) e.cited = true;
  };

  const agents = findings.filter((f) => f.type === "excessive_tool_permissions");
  const mcps = findings.filter((f) => f.type === "insecure_mcp_configuration");
  const skills = findings.filter((f) => f.type === "suspicious_agent_skill");
  const deps = findings.filter((f) => f.type === "vulnerable_dependency");
  if (!agents.length && !mcps.length && !skills.length && !deps.length) return { nodes: [], edges: [], citedIds: [] };

  // Agents: the ones with permission findings, or one generic agent if only MCP or skill findings exist.
  const agentIds: string[] = [];
  for (const f of agents) {
    const id = `agent:${f.component}`;
    mark(node(id, f.component, "agent", "agent", "Kiro agent"), f);
    if (!agentIds.includes(id)) agentIds.push(id);
  }
  if (!agentIds.length && (mcps.length || skills.length)) {
    node("agent:any", "Any agent in this repo", "agent", "agent", "loads the workspace config");
    agentIds.push("agent:any");
  }

  // Entry: repository text always reaches the agents; each suspicious skill is its own entry.
  if (agentIds.length) {
    node("entry:repo", "Repository content", "entry", "repo", "untrusted text the agent reads");
    for (const a of agentIds) edge("entry:repo", a, undefined, "reads");
  }
  for (const f of skills) {
    const id = `skill:${f.component}`;
    mark(node(id, f.component, "entry", "skill", "skill instructions"), f);
    for (const a of agentIds) edge(id, a, f, "instructs");
  }

  // Agent capabilities.
  for (const f of agents) {
    const a = `agent:${f.component}`;
    const caps: (keyof typeof IMPACT)[] =
      f.ruleId === "AGT-001" || f.ruleId === "AGT-004" ? ["shell", "write"] : f.ruleId === "AGT-002" ? ["shell"] : f.ruleId === "AGT-003" ? ["write"] : [];
    for (const c of caps) {
      const tool = c === "shell" ? node("tool:shell", "Shell", "reach", "tool", "no command allow-list") : node("tool:write", "File write", "reach", "tool", "any path");
      mark(tool, f);
      edge(a, tool.id, f, "can use");
      mark(node(IMPACT[c].id, IMPACT[c].label, "impact", "impact"), f);
      edge(tool.id, IMPACT[c].id, f);
    }
  }

  // What each skill asks for: through the shell when one exists, otherwise straight to the impact.
  for (const f of skills) {
    const imp = SKL_IMPACT[f.ruleId];
    if (!imp) continue;
    mark(node(IMPACT[imp].id, IMPACT[imp].label, "impact", "impact"), f);
    if (SKL_VIA_SHELL.has(f.ruleId) && nodes.has("tool:shell")) {
      mark(nodes.get("tool:shell")!, f);
      for (const a of agentIds) if (edges.has(`${a}->tool:shell`)) edge(a, "tool:shell", f, "can use");
      edge("tool:shell", IMPACT[imp].id, f);
    } else {
      edge(`skill:${f.component}`, IMPACT[imp].id, f);
    }
  }

  // MCP servers reach every agent in the workspace.
  for (const f of mcps) {
    const id = `mcp:${f.component}`;
    mark(node(id, f.component, "reach", "mcp", "MCP server"), f);
    for (const a of agentIds) edge(a, id, f, "loads");
    const imp = MCP_IMPACT[f.ruleId];
    if (imp) {
      mark(node(IMPACT[imp].id, IMPACT[imp].label, "impact", "impact"), f);
      edge(id, IMPACT[imp].id, f);
    }
  }

  // Dependencies: shipped with the app; a shell-capable agent can run that code.
  if (deps.length) {
    node("entry:app", "Application code", "entry", "app", "ships its dependencies");
    for (const f of deps) {
      const id = `dep:${f.component}@${f.currentVersion}`;
      mark(node(id, `${f.component} ${f.currentVersion}`.trim(), "reach", "dependency", f.recommendedVersion ? `fix: ${f.recommendedVersion}` : "dependency"), f);
      edge("entry:app", id, f, "imports");
      mark(node(IMPACT.cve.id, IMPACT.cve.label, "impact", "impact"), f);
      edge(id, IMPACT.cve.id, f);
      if (nodes.has("tool:shell")) edge("tool:shell", "entry:app", undefined, "can run");
    }
  }

  return { nodes: [...nodes.values()], edges: [...edges.values()], citedIds: [...cited].sort() };
}
