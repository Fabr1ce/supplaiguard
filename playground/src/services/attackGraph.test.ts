import { describe, expect, it } from "vitest";
import type { ResultFinding } from "../types/execution";
import { buildAttackGraph, citedFindingIds } from "./attackGraph";

const f = (id: string, type: string, ruleId: string, component: string, extra: Partial<ResultFinding> = {}): ResultFinding => ({
  id, type, ruleId, component, severity: "high", source: "x", description: "", currentVersion: "", recommendedVersion: "",
  evidence: [], remediationAvailable: true, ...extra,
});

// The Nightwatch Ops demo: exactly what the scanner reports for it.
const nightwatch = [
  f("SG-001", "insecure_mcp_configuration", "MCP-002", "pager"),
  f("SG-002", "excessive_tool_permissions", "AGT-003", "notes-writer"),
  f("SG-003", "excessive_tool_permissions", "AGT-002", "runbook-runner"),
  f("SG-004", "suspicious_agent_skill", "SKL-001", "incident-summary"),
  f("SG-005", "suspicious_agent_skill", "SKL-003", "incident-summary"),
  f("SG-006", "vulnerable_dependency", "", "minimist", { severity: "critical", currentVersion: "1.2.5", recommendedVersion: "1.2.6" }),
];

const has = (g: ReturnType<typeof buildAttackGraph>, from: string, to: string) => g.edges.some((e) => e.from === from && e.to === to);

describe("buildAttackGraph", () => {
  it("connects skills, agents, tools, MCP servers and dependencies to what they allow", () => {
    const g = buildAttackGraph(nightwatch);
    const col = Object.fromEntries(g.nodes.map((n) => [n.id, n.column]));
    expect(col["skill:incident-summary"]).toBe("entry");
    expect(col["agent:runbook-runner"]).toBe("agent");
    expect(col["mcp:pager"]).toBe("reach");
    expect(col["dep:minimist@1.2.5"]).toBe("reach");
    // a skill instructs every workspace agent; each agent loads the workspace MCP server
    expect(has(g, "skill:incident-summary", "agent:runbook-runner")).toBe(true);
    expect(has(g, "agent:notes-writer", "mcp:pager")).toBe(true);
    // capabilities follow the rules: AGT-002 is shell only, AGT-003 is write only
    expect(has(g, "agent:runbook-runner", "tool:shell")).toBe(true);
    expect(has(g, "agent:runbook-runner", "tool:write")).toBe(false);
    expect(has(g, "agent:notes-writer", "tool:write")).toBe(true);
    // impacts
    expect(has(g, "mcp:pager", "impact:noprompt")).toBe(true);
    // the skill acts through the agent's shell, so its impacts hang off the shell, not the skill
    expect(has(g, "tool:shell", "impact:exfil")).toBe(true);
    expect(has(g, "tool:shell", "impact:rce")).toBe(true);
    expect(has(g, "skill:incident-summary", "impact:exfil")).toBe(false);
    expect(has(g, "dep:minimist@1.2.5", "impact:cve")).toBe(true);
    // a shell can run the application code that loads the vulnerable dependency
    expect(has(g, "tool:shell", "entry:app")).toBe(true);
    expect(g.nodes.find((n) => n.id === "dep:minimist@1.2.5")?.severity).toBe("critical");
  });

  it("marks what Kiro's attack paths cite, and only that", () => {
    const g = buildAttackGraph(nightwatch, "1. SG-004 tells runbook-runner (SG-003) to upload tokens via the shell.");
    expect(g.citedIds).toEqual(["SG-003", "SG-004"]);
    expect(g.nodes.find((n) => n.id === "skill:incident-summary")?.cited).toBe(true);
    expect(g.nodes.find((n) => n.id === "mcp:pager")?.cited).toBe(false);
    expect(g.edges.find((e) => e.from === "agent:runbook-runner" && e.to === "tool:shell")?.cited).toBe(true);
  });

  it("links a skill straight to its impact when no agent has a shell", () => {
    const g = buildAttackGraph([f("SG-1", "suspicious_agent_skill", "SKL-001", "s")]);
    expect(has(g, "skill:s", "impact:exfil")).toBe(true);
  });

  it("uses one generic agent when only MCP or skill findings exist, and draws nothing without findings", () => {
    const g = buildAttackGraph([f("SG-1", "insecure_mcp_configuration", "MCP-001", "tools")]);
    expect(has(g, "agent:any", "mcp:tools")).toBe(true);
    expect(buildAttackGraph([]).nodes).toEqual([]);
  });

  it("reads finding ids only in the SG-123 form", () => {
    expect([...citedFindingIds("SG-001 and SG-12, not SG-x or XSG-1")]).toEqual(["SG-001", "SG-12"]);
    expect(citedFindingIds(null).size).toBe(0);
  });
});
