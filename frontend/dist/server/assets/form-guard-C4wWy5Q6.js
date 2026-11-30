import { useRef } from "react";
//#region src/lib/form-guard.ts
/**
* Anti-bot guards for forms.
* - Honeypot: a hidden field bots tend to fill in.
* - Timing trap: humans take more than ~1.5s to fill a form.
*/
function useFormGuard(minMs = 1500) {
	const mountedAt = useRef(Date.now());
	const honeypotRef = useRef(null);
	const check = () => {
		if (honeypotRef.current && honeypotRef.current.value.trim().length > 0) return {
			ok: false,
			reason: "honeypot"
		};
		if (Date.now() - mountedAt.current < minMs) return {
			ok: false,
			reason: "timing"
		};
		return { ok: true };
	};
	return {
		honeypotRef,
		check
	};
}
/** Hidden honeypot field. Visually hidden + aria-hidden + autocomplete off. */
var honeypotFieldProps = {
	type: "text",
	name: "company_website",
	tabIndex: -1,
	autoComplete: "off",
	"aria-hidden": true,
	style: {
		position: "absolute",
		left: "-9999px",
		width: "1px",
		height: "1px",
		opacity: 0,
		pointerEvents: "none"
	}
};
//#endregion
export { useFormGuard as n, honeypotFieldProps as t };
