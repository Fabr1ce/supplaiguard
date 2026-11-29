import { ShieldCheck, ShieldQuestion } from "lucide-react";
import type { Results } from "../../types/execution";

/**
 * Honest about what was checked. With a fix, the scanner's re-check of the changed copy is shown. That is a re-scan,
 * not the Verification agent: a finding is only marked resolved after the Verification agent confirms it.
 */
export default function VerificationResults({ r }: { r: Results }) {
  const re = r.fix?.available ? r.fix.recheck : null;
  if (re) {
    const done = re.complete !== false;
    return (
      <section className="glass p-5" aria-labelledby="vr">
        <h2 id="vr" className="text-lg font-semibold">Verification</h2>
        <div className="mt-3 flex items-start gap-3">
          <ShieldCheck className={`mt-0.5 h-6 w-6 ${done ? "text-ok" : "text-warn"}`} aria-hidden />
          <div className="text-sm">
            <p className="font-medium">{done ? `Scanner re-check: ${re.cleared} cleared, ${re.remaining} still open` : "Scanner re-check did not complete"}</p>
            <p className="mt-1 text-mute">
              After the agent changed a copy of the demo, the deterministic scanner ran again on it (outcome: {re.outcome || "unknown"}).
              {done ? "" : " An incomplete re-scan confirms nothing."} Tests were not run, and nothing is called resolved until a person reviews the draft
              pull request and the Verification agent re-checks it after the merge.
            </p>
          </div>
        </div>
      </section>
    );
  }
  return (
    <section className="glass p-5" aria-labelledby="vr">
      <h2 id="vr" className="text-lg font-semibold">Verification</h2>
      <div className="mt-3 flex items-start gap-3">
        <ShieldQuestion className="mt-0.5 h-6 w-6 text-mute" aria-hidden />
        <div className="text-sm">
          <p className="font-medium">Not run</p>
          <p className="mt-1 text-mute">
            {r.fix
              ? "Remediation was requested for this run, but no scanner re-check is available (the agent proposed no allowed change, or the saved files expired). "
              : "This run made no change. "}
            A finished GitHub Actions run does not mean a vulnerability was fixed. SupplAIGuard marks a finding resolved only after
            the Verification agent re-runs the scanner on a changed repository and the finding is gone, so all {r.findings.length} findings remain open.
          </p>
          <p className="mt-2 text-xs text-mute">Possible verification outcomes in the full workflow: PASS, FAIL, NEEDS_REVIEW, INCOMPLETE.</p>
        </div>
      </div>
    </section>
  );
}
