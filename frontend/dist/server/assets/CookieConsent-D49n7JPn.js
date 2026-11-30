import { t as Button } from "./button-Dkpg6g2Z.js";
import { t as track } from "./analytics-V-kZpvEv.js";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { jsx, jsxs } from "react/jsx-runtime";
//#region src/components/site/CookieConsent.tsx
var STORAGE_KEY = "innrly_cookie_consent_v1";
function checkGpcSignal() {
	if (typeof window === "undefined") return false;
	const nav = window.navigator;
	return nav.globalPrivacyControl === true || nav.globalPrivacyControl === "1" || window.globalPrivacyControl === true;
}
function updateGoogleConsent(status) {
	if (typeof window !== "undefined" && typeof window.gtag === "function") window.gtag("consent", "update", {
		analytics_storage: status === "accepted" ? "granted" : "denied",
		ad_storage: status === "accepted" ? "granted" : "denied",
		ad_user_data: status === "accepted" ? "granted" : "denied",
		ad_personalization: status === "accepted" ? "granted" : "denied"
	});
}
/**
* Lightweight EU/UK & US/CCPA compliant cookie consent banner.
*
* Honors Global Privacy Control (GPC), integrates Google Consent Mode v2,
* and allows persistent preference management via the footer.
*/
function CookieConsent() {
	const [visible, setVisible] = useState(false);
	const [isGpcActive, setIsGpcActive] = useState(false);
	useEffect(() => {
		const handleOpen = () => {
			setIsGpcActive(checkGpcSignal());
			setVisible(true);
		};
		window.addEventListener("open-cookie-preferences", handleOpen);
		window.openCookieConsent = handleOpen;
		const isGpc = checkGpcSignal();
		setIsGpcActive(isGpc);
		if (isGpc) {
			window.__cookieConsent = "rejected";
			updateGoogleConsent("rejected");
		} else try {
			const stored = localStorage.getItem(STORAGE_KEY);
			if (stored) {
				window.__cookieConsent = stored;
				updateGoogleConsent(stored);
			} else setVisible(true);
		} catch {
			setVisible(true);
		}
		return () => {
			window.removeEventListener("open-cookie-preferences", handleOpen);
		};
	}, []);
	function decide(choice) {
		try {
			localStorage.setItem(STORAGE_KEY, choice);
			window.__cookieConsent = choice;
		} catch {}
		updateGoogleConsent(choice);
		track("cookie_consent", { choice });
		setVisible(false);
	}
	if (!visible) return null;
	return /* @__PURE__ */ jsx("div", {
		role: "dialog",
		"aria-live": "polite",
		"aria-label": "Cookie and privacy preferences",
		className: "fixed inset-x-0 bottom-0 z-[110] border-t border-border bg-background/95 backdrop-blur sm:bottom-4 sm:left-4 sm:right-4 sm:rounded-2xl sm:border sm:shadow-2xl",
		children: /* @__PURE__ */ jsxs("div", {
			className: "mx-auto flex max-w-6xl flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6",
			children: [/* @__PURE__ */ jsxs("div", {
				className: "space-y-1 text-sm text-muted-foreground",
				children: [/* @__PURE__ */ jsxs("div", {
					className: "flex items-center gap-2",
					children: [/* @__PURE__ */ jsx("p", {
						className: "font-semibold text-foreground",
						children: "Privacy & Cookie Choices"
					}), isGpcActive && /* @__PURE__ */ jsx("span", {
						className: "inline-flex items-center rounded-full bg-accent/15 px-2 py-0.5 text-[11px] font-medium text-accent",
						children: "GPC Signal Active"
					})]
				}), /* @__PURE__ */ jsxs("p", { children: [
					"We respect your privacy. Under CCPA/CPRA, you have the right to opt out of the sale or sharing of your personal information.",
					" ",
					isGpcActive ? "Your browser's Global Privacy Control (GPC) signal is active and non-essential tracking is disabled." : "We use cookies to ensure site functionality and measure performance.",
					" ",
					"See our",
					" ",
					/* @__PURE__ */ jsx(Link, {
						to: "/legal/privacy",
						className: "text-accent underline",
						children: "Privacy Policy"
					}),
					" ",
					"and",
					" ",
					/* @__PURE__ */ jsx(Link, {
						to: "/legal/cookies",
						className: "text-accent underline",
						children: "Cookie Policy"
					}),
					"."
				] })]
			}), /* @__PURE__ */ jsxs("div", {
				className: "flex shrink-0 flex-wrap items-center gap-2",
				children: [
					/* @__PURE__ */ jsx(Button, {
						variant: "outline",
						size: "sm",
						className: "border-border bg-background/40 hover:bg-background/80",
						onClick: () => decide("rejected"),
						"aria-label": "Reject non-essential tracking and opt out",
						children: "Reject All / Opt-Out"
					}),
					!isGpcActive && /* @__PURE__ */ jsx(Button, {
						size: "sm",
						className: "bg-cta hover:opacity-90",
						onClick: () => decide("accepted"),
						"aria-label": "Accept essential and analytics cookies",
						children: "Accept All"
					}),
					isGpcActive && /* @__PURE__ */ jsx(Button, {
						size: "sm",
						variant: "secondary",
						onClick: () => setVisible(false),
						children: "Close"
					})
				]
			})]
		})
	});
}
//#endregion
export { CookieConsent };
