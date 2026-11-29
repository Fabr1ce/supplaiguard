export function duration(start: string | null, end: string | null, now = Date.now()): string {
  if (!start) return "–";
  const ms = (end ? Date.parse(end) : now) - Date.parse(start);
  if (!Number.isFinite(ms) || ms < 0) return "–";
  const s = Math.round(ms / 1000);
  return s < 60 ? `${s}s` : `${Math.floor(s / 60)}m ${s % 60}s`;
}

export const time = (iso: string | null) => (iso ? new Date(iso).toLocaleString() : "–");

export type Outcome = "ready" | "queued" | "in_progress" | "success" | "failure" | "cancelled";

/** Maps GitHub's status and conclusion to the states shown in the UI. */
export function outcome(status: string | undefined, conclusion: string | null | undefined): Outcome {
  if (!status) return "ready";
  if (status === "queued") return "queued";
  if (status === "in_progress") return "in_progress";
  if (conclusion === "success") return "success";
  if (conclusion === "cancelled") return "cancelled";
  return "failure";
}

export const OUTCOME_LABEL: Record<Outcome, string> = {
  ready: "Ready",
  queued: "Queued",
  in_progress: "In progress",
  success: "Completed successfully",
  failure: "Failed",
  cancelled: "Cancelled",
};

export function findingsMarkdown(demoId: string, runUrl: string, findings: { id: string; ruleId: string; severity: string; component: string; source: string }[]): string {
  const rows = findings.map((f) => `| ${f.id} | ${f.ruleId || "dependency"} | ${f.severity} | ${f.component} | ${f.source} |`);
  return [`# SupplAIGuard results: ${demoId}`, "", `Run: ${runUrl}`, "", "| Id | Rule | Severity | Component | Source |", "|---|---|---|---|---|", ...rows, ""].join("\n");
}

const esc = (v: unknown) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);

/**
 * A self-contained HTML report (no scripts, no external requests) built from the results the page already shows.
 * Every value is escaped, because finding text quotes repository content.
 */
export function findingsHtml(r: { demoId: string; runUrl: string; scanId: string; scannerVersion: string; bySeverity: Record<string, number>; findings: { id: string; ruleId: string; severity: string; component: string; source: string; description: string; currentVersion: string; recommendedVersion: string }[] }): string {
  const rows = r.findings.map((f) => `<tr><td>${esc(f.id)}</td><td>${esc(f.ruleId || "dependency")}</td><td class="s-${esc(f.severity).replace(/[^a-z]/g, "")}">${esc(f.severity)}</td><td>${esc(f.component)}</td><td>${esc(f.source)}</td><td>${esc(f.description)}${f.currentVersion ? ` (${esc(f.currentVersion)}${f.recommendedVersion ? ` → ${esc(f.recommendedVersion)}` : ""})` : ""}</td></tr>`).join("");
  const sev = Object.entries(r.bySeverity).map(([k, v]) => `${esc(k)}: ${esc(v)}`).join(", ") || "none";
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SupplAIGuard report: ${esc(r.demoId)}</title>`
    + `<style>body{font:15px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;background:#0f0c18;color:#ece8f5}a{color:#8fd36b}table{border-collapse:collapse;width:100%}td,th{border:1px solid #3a3350;padding:.4rem .6rem;text-align:left;vertical-align:top}th{background:#1c1730}.s-critical,.s-high{color:#ff7a7a}.s-medium{color:#ffb35c}.s-low{color:#8fd36b}</style>`
    + `<body><h1>SupplAIGuard report: ${esc(r.demoId)}</h1><p>Scan ${esc(r.scanId)}, scanner ${esc(r.scannerVersion)}. Findings by severity: ${sev}.</p>`
    + `<p><a href="${esc(r.runUrl)}">GitHub Actions run</a></p>`
    + (r.findings.length ? `<table><thead><tr><th>Id</th><th>Rule</th><th>Severity</th><th>Component</th><th>Source</th><th>Detail</th></tr></thead><tbody>${rows}</tbody></table>` : "<p>The scan reported no findings.</p>")
    + `</body></html>`;
}
