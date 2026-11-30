//#region src/lib/trial-modal-events.ts
/** Event helper for any CTA button to open the trial modal without eagerly importing its bundle. */
function openTrialModal() {
	if (typeof window !== "undefined") window.dispatchEvent(new CustomEvent("innrly:open-trial"));
}
//#endregion
export { openTrialModal as t };
