/** Event helper for any CTA button to open the trial modal without eagerly importing its bundle. */
export function openTrialModal() {
  if (typeof window !== "undefined") {
    window.dispatchEvent(new CustomEvent("innrly:open-trial"));
  }
}
