import { t as openTrialModal } from "./trial-modal-events-C_pAkjM1.js";
import { t as track } from "./analytics-V-kZpvEv.js";
import { useLocation } from "@tanstack/react-router";
import { jsx, jsxs } from "react/jsx-runtime";
import { ArrowRight } from "lucide-react";
//#region src/components/site/StickyMobileCta.tsx
/**
* Mobile-only sticky CTA bar. Hidden on form pages where it would be redundant.
* Opens the 90-day trial modal directly so it's always one tap away.
*/
function StickyMobileCta() {
	const { pathname } = useLocation();
	if (pathname.startsWith("/contact") || pathname.startsWith("/onboarding") || pathname.startsWith("/legal")) return null;
	return /* @__PURE__ */ jsx("div", {
		className: "fixed inset-x-0 bottom-0 z-40 border-t border-border bg-background/95 px-4 py-3 backdrop-blur-md sm:hidden",
		children: /* @__PURE__ */ jsxs("div", {
			className: "flex items-center justify-between gap-3",
			children: [/* @__PURE__ */ jsxs("div", {
				className: "min-w-0",
				children: [/* @__PURE__ */ jsx("div", {
					className: "truncate text-sm font-semibold text-foreground",
					children: "Try Innrly free for 90 days"
				}), /* @__PURE__ */ jsx("div", {
					className: "truncate text-[11px] text-muted-foreground",
					children: "Full platform · No credit card"
				})]
			}), /* @__PURE__ */ jsxs("button", {
				type: "button",
				onClick: () => {
					track("cta_click", {
						cta: "open_trial",
						location: "sticky_mobile_cta"
					});
					openTrialModal();
				},
				className: "inline-flex shrink-0 items-center gap-1 rounded-md bg-cta px-3.5 py-2 text-sm font-semibold text-primary-foreground",
				children: ["Start trial ", /* @__PURE__ */ jsx(ArrowRight, { className: "h-3.5 w-3.5" })]
			})]
		})
	});
}
//#endregion
export { StickyMobileCta };
