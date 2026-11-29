/**
 * Pulls named sections out of the agent's triage text so the page can point at what Kiro adds beyond a scanner.
 * The text is untrusted: sections are returned as plain strings and rendered as text, never as HTML or markdown.
 * The workflow asks for "## Summary", "## Attack paths", "## Dependency use" and "## Top fixes", but older runs used
 * numbered items ("(2) attack paths ..."), so both shapes are read.
 */
export type SectionKey = "attackPaths" | "dependencyUse" | "topFixes";

const START: Record<SectionKey, RegExp> = {
  attackPaths: /^\s*(?:#{1,4}\s*|\*\*|\(?\d\)?[.)]\s*)?\**\s*attack paths?\b/i,
  dependencyUse: /^\s*(?:#{1,4}\s*|\*\*|\(?\d\)?[.)]\s*)?\**\s*(?:dependency use|vulnerable dependenc|dependenc\w* (?:reachab|usage)|reachability)/i,
  topFixes: /^\s*(?:#{1,4}\s*|\*\*|\(?\d\)?[.)]\s*)?\**\s*(?:top fixes|priority fixes|fixes in priority|recommended fixes)/i,
};
// Numbered lines are headings only in the older numbered shape, and only when the number is higher than the section's own,
// so the items of a numbered list inside a "## Attack paths" section do not end it.
const MD_OR_BOLD_HEADING = /^\s*(?:#{1,4}\s+\S|\*\*[^*\n]{3,80}\*\*:?\s*$)/;
const NUMBERED = /^\s*\(?(\d)\)?[.)]\s+\**[A-Za-z]/;
const MAX_LINES = 40;
const MAX_CHARS = 4000;

export function extractSection(text: string, key: SectionKey): string | null {
  const lines = text.split(/\r?\n/);
  const i = lines.findIndex((l) => START[key].test(l));
  if (i < 0) return null;
  const startNum = /^\s*\(?(\d)\)?[.)]\s/.exec(lines[i]);
  const out: string[] = [lines[i].replace(/^\s*(?:#{1,4}\s*|\(?\d\)?[.)]\s*)/, "").replace(/\*\*/g, "").trim()];
  for (let j = i + 1; j < lines.length && out.length < MAX_LINES; j++) {
    if (START[key].test(lines[j])) continue;
    if (MD_OR_BOLD_HEADING.test(lines[j])) break;
    const n = NUMBERED.exec(lines[j]);
    if (n && startNum && Number(n[1]) > Number(startNum[1])) break;
    out.push(lines[j]);
  }
  const body = out.join("\n").trim().slice(0, MAX_CHARS);
  // A heading with nothing under it is not a finding.
  return body.split("\n").filter((l) => l.trim()).length > 1 || body.length > 80 ? body : null;
}
