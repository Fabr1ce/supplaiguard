import { describe, expect, it } from "vitest";
import { extractSection } from "./triageSections";

const modern = `## Summary
Five lines.
## Attack paths
1. MCP-001 auto-approve (SG-001) lets the agent run any tool, which reads .env (SG-004).
2. AGT-004 shell plus write (SG-007) can rewrite the MCP config.
## Dependency use
minimist is imported in src/cli.js.
## Top fixes
1. Pin demo-mcp-server.`;

describe("extractSection", () => {
  it("reads the headed sections and stops at the next heading", () => {
    const a = extractSection(modern, "attackPaths")!;
    expect(a).toContain("SG-001");
    expect(a).toContain("AGT-004");
    expect(a).not.toContain("minimist");
    expect(extractSection(modern, "dependencyUse")).toContain("src/cli.js");
    expect(extractSection(modern, "topFixes")).toContain("Pin demo-mcp-server");
  });
  it("reads numbered and bold shapes from older runs", () => {
    const t = "(1) Summary\nok\n(2) Attack paths\nA chains to B across two files, which is not obvious from either finding alone.\n(3) Dependencies\nx";
    expect(extractSection(t, "attackPaths")).toContain("chains to B");
    expect(extractSection("**Attack paths**\nSG-1 then SG-2 reach the shell through the MCP server.\n**Top fixes**\nz", "attackPaths")).toContain("SG-2");
  });
  it("returns null when there is no section or it is empty", () => {
    expect(extractSection("just text", "attackPaths")).toBeNull();
    expect(extractSection("## Attack paths\n## Top fixes\nx", "attackPaths")).toBeNull();
  });
  it("caps the length and keeps it as plain text", () => {
    const long = "## Attack paths\n" + "<script>alert(1)</script> ".repeat(400);
    const s = extractSection(long, "attackPaths")!;
    expect(s.length).toBeLessThanOrEqual(4000);
    expect(s).toContain("<script>"); // returned verbatim: the component renders it as text
  });
});
