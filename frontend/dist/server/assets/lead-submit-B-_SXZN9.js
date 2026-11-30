import { t as track } from "./analytics-V-kZpvEv.js";
//#region src/lib/lead-submit.ts
var RECAPTCHA_SITE_KEY = "6LcVJrkkAAAAABsSLGi1FDOjAtIyby9UNsBQPUCd";
var recaptchaLoadPromise = null;
/**
* Lazy loads Google reCAPTCHA v3 on-demand so it doesn't block initial page load
* on non-form routes across the marketing site.
*/
function loadRecaptcha() {
	if (typeof window === "undefined") return Promise.resolve(false);
	const win = window;
	if (win.grecaptcha && typeof win.grecaptcha.execute === "function") return Promise.resolve(true);
	if (recaptchaLoadPromise) return recaptchaLoadPromise;
	recaptchaLoadPromise = new Promise((resolve) => {
		if (document.querySelector("script[src*=\"recaptcha/api.js\"]")) {
			resolve(true);
			return;
		}
		const script = document.createElement("script");
		script.src = `https://www.google.com/recaptcha/api.js?render=${RECAPTCHA_SITE_KEY}&ver=3.0`;
		script.async = true;
		script.onload = () => resolve(true);
		script.onerror = () => resolve(false);
		document.head.appendChild(script);
	});
	return recaptchaLoadPromise;
}
async function getRecaptchaToken(action = "lead_submit") {
	if (typeof window === "undefined") return null;
	try {
		if (!await loadRecaptcha()) return null;
		const grecaptcha = window.grecaptcha;
		if (!grecaptcha || typeof grecaptcha.execute !== "function") return null;
		return new Promise((resolve) => {
			try {
				grecaptcha.ready(() => {
					grecaptcha.execute(RECAPTCHA_SITE_KEY, { action }).then((token) => resolve(token)).catch(() => resolve(null));
				});
			} catch {
				resolve(null);
			}
		});
	} catch {
		return null;
	}
}
async function submitLead(payload) {
	const url = "/api/leads";
	const isNewsletter = payload.kind === "newsletter";
	let recaptchaToken = null;
	try {
		recaptchaToken = await getRecaptchaToken(payload.source || (isNewsletter ? "newsletter" : "lead_submit"));
	} catch {}
	try {
		const res = await fetch(url, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({
				...payload,
				recaptcha_token: recaptchaToken,
				submittedAt: (/* @__PURE__ */ new Date()).toISOString()
			})
		});
		const data = await res.json().catch(() => ({}));
		if (!res.ok) {
			track(isNewsletter ? "newsletter_signup" : "form_submit", {
				source: payload.source,
				ok: false,
				status: res.status
			});
			const errorMsg = data?.detail || data?.message || `HTTP ${res.status}`;
			return {
				ok: false,
				error: errorMsg,
				message: errorMsg
			};
		}
		track(isNewsletter ? "newsletter_signup" : "form_submit", {
			source: payload.source,
			ok: true
		});
		return {
			ok: true,
			message: data?.message,
			data
		};
	} catch (e) {
		const error = e instanceof Error ? e.message : "network error";
		track(isNewsletter ? "newsletter_signup" : "form_submit", {
			source: payload.source,
			ok: false,
			error
		});
		return {
			ok: false,
			error,
			message: error
		};
	}
}
//#endregion
export { submitLead as t };
