import { t as Button } from "./button-Dkpg6g2Z.js";
import "./trial-modal-events-C_pAkjM1.js";
import { t as isDisposableEmail } from "./disposable-domains-BqFaaiJH.js";
import { t as Input } from "./input-B8Q2ztVi.js";
import { t as Label } from "./label-DBD1bRRP.js";
import { t as submitLead } from "./lead-submit-B-_SXZN9.js";
import { n as useFormGuard, t as honeypotFieldProps } from "./form-guard-C4wWy5Q6.js";
import { useEffect, useState } from "react";
import { Link } from "@tanstack/react-router";
import { Fragment, jsx, jsxs } from "react/jsx-runtime";
import { ArrowUpRight, Check, Clock, CreditCard, Loader2, Sparkles, X } from "lucide-react";
import { z } from "zod";
import { toast } from "sonner";
//#region src/components/site/TrialModal.tsx
var SESSION_KEY = "innrly_trial_modal_seen";
var schema = z.object({
	name: z.string().trim().min(1, "Required").max(100),
	email: z.string().trim().email("Enter a valid work email").max(255).refine((val) => !isDisposableEmail(val), { message: "Please enter a valid work email (temporary/disposable inboxes not accepted)" }),
	company: z.string().trim().min(1, "Required").max(150),
	role: z.string().trim().min(1, "Required").max(100),
	phone: z.string().trim().min(7, "Enter a valid phone").max(30),
	properties: z.string().trim().min(1, "Required").max(20),
	pms: z.string().trim().max(100).optional()
});
var benefits = [
	"Full platform access — BI, A/P automation, night audit, labor",
	"Connect your PMS, accounting, and payroll in days",
	"Dedicated onboarding specialist for your portfolio",
	"No credit card. No contract. Cancel anytime."
];
function TrialModal() {
	const [open, setOpen] = useState(false);
	const [submitting, setSubmitting] = useState(false);
	const [done, setDone] = useState(false);
	const [showMore, setShowMore] = useState(false);
	const guard = useFormGuard(2500);
	useEffect(() => {
		if (typeof window === "undefined") return;
		if (sessionStorage.getItem(SESSION_KEY)) return;
		const t = setTimeout(() => {
			setOpen(true);
			sessionStorage.setItem(SESSION_KEY, "1");
		}, 600);
		return () => clearTimeout(t);
	}, []);
	useEffect(() => {
		const handler = () => setOpen(true);
		window.addEventListener("innrly:open-trial", handler);
		return () => window.removeEventListener("innrly:open-trial", handler);
	}, []);
	useEffect(() => {
		if (!open) return;
		const prev = document.body.style.overflow;
		document.body.style.overflow = "hidden";
		return () => {
			document.body.style.overflow = prev;
		};
	}, [open]);
	useEffect(() => {
		if (!open) return;
		const onKey = (e) => {
			if (e.key === "Escape") setOpen(false);
		};
		window.addEventListener("keydown", onKey);
		return () => window.removeEventListener("keydown", onKey);
	}, [open]);
	if (!open) return null;
	async function onSubmit(e) {
		e.preventDefault();
		if (!guard.check().ok) {
			setDone(true);
			return;
		}
		const fd = new FormData(e.currentTarget);
		fd.delete("company_website");
		const raw = Object.fromEntries(fd.entries());
		const parsed = schema.safeParse(raw);
		if (!parsed.success) {
			toast.error(parsed.error.issues[0]?.message ?? "Please check the form");
			return;
		}
		setSubmitting(true);
		const res = await submitLead({
			...parsed.data,
			source: "trial"
		});
		setSubmitting(false);
		if (!res.ok) {
			toast.error(res.error ?? "Could not submit — please try again");
			return;
		}
		setDone(true);
	}
	return /* @__PURE__ */ jsx("div", {
		className: "fixed inset-0 z-[100] flex items-center justify-center bg-background/85 p-3 backdrop-blur-md animate-in fade-in duration-200 sm:p-6",
		role: "dialog",
		"aria-modal": "true",
		"aria-labelledby": "trial-modal-title",
		onClick: () => setOpen(false),
		children: /* @__PURE__ */ jsxs("div", {
			className: "relative grid w-full max-w-5xl max-h-[92dvh] grid-cols-1 overflow-y-auto overscroll-contain rounded-2xl border border-border bg-card shadow-elevated animate-in zoom-in-95 fade-in slide-in-from-bottom-4 duration-300 md:grid-cols-2 md:max-h-[90dvh]",
			onClick: (e) => e.stopPropagation(),
			children: [
				/* @__PURE__ */ jsx("button", {
					type: "button",
					onClick: () => setOpen(false),
					"aria-label": "Close",
					className: "absolute right-3 top-3 z-10 inline-flex h-9 w-9 items-center justify-center rounded-full border border-border/60 bg-background/60 text-muted-foreground transition-colors hover:bg-muted hover:text-foreground",
					children: /* @__PURE__ */ jsx(X, { className: "h-4 w-4" })
				}),
				/* @__PURE__ */ jsxs("div", {
					className: "relative hidden overflow-hidden bg-hero p-8 md:flex md:flex-col md:justify-between md:p-10",
					children: [
						/* @__PURE__ */ jsxs("div", {
							className: "absolute inset-0 opacity-60",
							"aria-hidden": true,
							children: [/* @__PURE__ */ jsx("div", { className: "absolute left-10 top-10 h-64 w-64 rounded-full bg-primary/30 blur-3xl" }), /* @__PURE__ */ jsx("div", { className: "absolute right-0 bottom-0 h-72 w-72 rounded-full bg-accent/20 blur-3xl" })]
						}),
						/* @__PURE__ */ jsxs("div", {
							className: "relative",
							children: [
								/* @__PURE__ */ jsxs("span", {
									className: "inline-flex items-center gap-1.5 rounded-full border border-accent/40 bg-accent/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-accent",
									children: [/* @__PURE__ */ jsx(Sparkles, { className: "h-3.5 w-3.5" }), " Limited launch offer"]
								}),
								/* @__PURE__ */ jsxs("h2", {
									id: "trial-modal-title",
									className: "mt-5 text-3xl font-bold leading-tight text-foreground",
									children: [
										"Try Innrly free for",
										" ",
										/* @__PURE__ */ jsx("span", {
											className: "text-gradient",
											children: "90 days."
										})
									]
								}),
								/* @__PURE__ */ jsx("p", {
									className: "mt-3 text-sm text-muted-foreground",
									children: "Full platform. Every property. Zero risk. See what your back office looks like when the spreadsheets are gone."
								}),
								/* @__PURE__ */ jsx("ul", {
									className: "mt-6 space-y-3",
									children: benefits.map((b) => /* @__PURE__ */ jsxs("li", {
										className: "flex items-start gap-2.5 text-sm text-foreground/90",
										children: [/* @__PURE__ */ jsx("span", {
											className: "mt-0.5 inline-flex h-5 w-5 flex-none items-center justify-center rounded-full bg-cta",
											children: /* @__PURE__ */ jsx(Check, { className: "h-3 w-3 text-primary-foreground" })
										}), b]
									}, b))
								}),
								/* @__PURE__ */ jsxs("div", {
									className: "mt-6",
									children: [/* @__PURE__ */ jsx("p", {
										className: "text-[10px] font-bold uppercase tracking-widest text-accent",
										children: "New in Innrly"
									}), /* @__PURE__ */ jsxs("div", {
										className: "mt-2 grid gap-2",
										children: [/* @__PURE__ */ jsxs(Link, {
											to: "/solutions/innrly-shift",
											target: "_blank",
											rel: "noopener",
											className: "group flex items-center gap-3 rounded-lg border border-border/40 bg-surface/40 p-3 transition-colors hover:border-accent/40 hover:bg-surface/60",
											children: [
												/* @__PURE__ */ jsx("span", {
													className: "inline-flex h-8 w-8 flex-none items-center justify-center rounded-md bg-accent/15 text-accent",
													children: /* @__PURE__ */ jsx(Clock, { className: "h-4 w-4" })
												}),
												/* @__PURE__ */ jsxs("span", {
													className: "min-w-0 flex-1",
													children: [/* @__PURE__ */ jsxs("span", {
														className: "flex items-center gap-1.5",
														children: [/* @__PURE__ */ jsx("span", {
															className: "text-sm font-semibold text-foreground",
															children: "Innrly Shift"
														}), /* @__PURE__ */ jsx("span", {
															className: "rounded-full bg-success/15 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-success",
															children: "Included"
														})]
													}), /* @__PURE__ */ jsx("span", {
														className: "block truncate text-[11px] text-muted-foreground",
														children: "Face-ID labor in 5 minutes"
													})]
												}),
												/* @__PURE__ */ jsx(ArrowUpRight, { className: "h-3.5 w-3.5 text-muted-foreground transition-colors group-hover:text-accent" })
											]
										}), /* @__PURE__ */ jsxs(Link, {
											to: "/solutions/innrly-pay",
											target: "_blank",
											rel: "noopener",
											className: "group flex items-center gap-3 rounded-lg border border-border/40 bg-surface/40 p-3 transition-colors hover:border-accent/40 hover:bg-surface/60",
											children: [
												/* @__PURE__ */ jsx("span", {
													className: "inline-flex h-8 w-8 flex-none items-center justify-center rounded-md bg-accent/15 text-accent",
													children: /* @__PURE__ */ jsx(CreditCard, { className: "h-4 w-4" })
												}),
												/* @__PURE__ */ jsxs("span", {
													className: "min-w-0 flex-1",
													children: [/* @__PURE__ */ jsxs("span", {
														className: "flex items-center gap-1.5",
														children: [/* @__PURE__ */ jsx("span", {
															className: "text-sm font-semibold text-foreground",
															children: "Innrly Pay"
														}), /* @__PURE__ */ jsx("span", {
															className: "rounded-full bg-accent/15 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-accent",
															children: "Add-on"
														})]
													}), /* @__PURE__ */ jsx("span", {
														className: "block truncate text-[11px] text-muted-foreground",
														children: "Virtual Cards + ACH, no bank logins"
													})]
												}),
												/* @__PURE__ */ jsx(ArrowUpRight, { className: "h-3.5 w-3.5 text-muted-foreground transition-colors group-hover:text-accent" })
											]
										})]
									})]
								})
							]
						}),
						/* @__PURE__ */ jsxs("div", {
							className: "relative mt-6 rounded-xl border border-border/40 bg-surface/40 p-4",
							children: [/* @__PURE__ */ jsx("p", {
								className: "text-xs uppercase tracking-wider text-muted-foreground",
								children: "Trusted across"
							}), /* @__PURE__ */ jsx("p", {
								className: "mt-1 text-lg font-bold text-foreground",
								children: "200+ hotels · 17,000+ rooms · 1,500+ users"
							})]
						})
					]
				}),
				/* @__PURE__ */ jsx("div", {
					className: "flex flex-col bg-card p-6 sm:p-10",
					children: done ? /* @__PURE__ */ jsxs("div", {
						className: "flex flex-1 flex-col items-center justify-center text-center",
						children: [
							/* @__PURE__ */ jsx("div", {
								className: "flex h-14 w-14 items-center justify-center rounded-full bg-cta",
								children: /* @__PURE__ */ jsx(Check, { className: "h-7 w-7 text-primary-foreground" })
							}),
							/* @__PURE__ */ jsx("h3", {
								className: "mt-5 text-xl font-semibold text-foreground",
								children: "You're in. Welcome to Innrly."
							}),
							/* @__PURE__ */ jsx("p", {
								className: "mt-2 max-w-sm text-sm text-muted-foreground",
								children: "Our team will reach out within one business day to schedule your onboarding and activate your 90-day trial."
							}),
							/* @__PURE__ */ jsx(Button, {
								className: "mt-6 bg-cta hover:opacity-90",
								onClick: () => setOpen(false),
								children: "Close"
							})
						]
					}) : /* @__PURE__ */ jsxs(Fragment, { children: [
						/* @__PURE__ */ jsxs("div", {
							className: "md:hidden",
							children: [
								/* @__PURE__ */ jsxs("span", {
									className: "inline-flex items-center gap-1.5 rounded-full border border-accent/40 bg-accent/10 px-3 py-1 text-xs font-semibold uppercase tracking-wider text-accent",
									children: [/* @__PURE__ */ jsx(Sparkles, { className: "h-3.5 w-3.5" }), " 90-day free trial"]
								}),
								/* @__PURE__ */ jsxs("h2", {
									className: "mt-3 text-2xl font-bold text-foreground",
									children: [
										"Try Innrly free for",
										" ",
										/* @__PURE__ */ jsx("span", {
											className: "text-gradient",
											children: "90 days."
										})
									]
								}),
								/* @__PURE__ */ jsxs("div", {
									className: "mt-4 grid grid-cols-2 gap-2",
									children: [/* @__PURE__ */ jsxs(Link, {
										to: "/solutions/innrly-shift",
										target: "_blank",
										rel: "noopener",
										onClick: () => setOpen(false),
										className: "flex items-start gap-2 rounded-lg border border-border/60 bg-surface/50 p-2.5",
										children: [/* @__PURE__ */ jsx("span", {
											className: "inline-flex h-7 w-7 flex-none items-center justify-center rounded-md bg-accent/15 text-accent",
											children: /* @__PURE__ */ jsx(Clock, { className: "h-3.5 w-3.5" })
										}), /* @__PURE__ */ jsxs("span", {
											className: "min-w-0",
											children: [/* @__PURE__ */ jsx("span", {
												className: "block text-[12px] font-semibold text-foreground",
												children: "Innrly Shift"
											}), /* @__PURE__ */ jsx("span", {
												className: "mt-0.5 inline-block rounded-full bg-success/15 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-success",
												children: "Included"
											})]
										})]
									}), /* @__PURE__ */ jsxs(Link, {
										to: "/solutions/innrly-pay",
										target: "_blank",
										rel: "noopener",
										onClick: () => setOpen(false),
										className: "flex items-start gap-2 rounded-lg border border-border/60 bg-surface/50 p-2.5",
										children: [/* @__PURE__ */ jsx("span", {
											className: "inline-flex h-7 w-7 flex-none items-center justify-center rounded-md bg-accent/15 text-accent",
											children: /* @__PURE__ */ jsx(CreditCard, { className: "h-3.5 w-3.5" })
										}), /* @__PURE__ */ jsxs("span", {
											className: "min-w-0",
											children: [/* @__PURE__ */ jsx("span", {
												className: "block text-[12px] font-semibold text-foreground",
												children: "Innrly Pay"
											}), /* @__PURE__ */ jsx("span", {
												className: "mt-0.5 inline-block rounded-full bg-accent/15 px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wider text-accent",
												children: "Add-on"
											})]
										})]
									})]
								})
							]
						}),
						/* @__PURE__ */ jsx("h3", {
							className: "hidden text-xl font-semibold text-foreground md:block",
							children: "Start your 90-day trial"
						}),
						/* @__PURE__ */ jsx("p", {
							className: "mt-1 text-sm text-muted-foreground",
							children: "Tell us about your portfolio — we'll set you up with full access."
						}),
						/* @__PURE__ */ jsxs("form", {
							onSubmit,
							className: "mt-5 grid gap-3.5 sm:grid-cols-2",
							children: [
								/* @__PURE__ */ jsx("input", {
									ref: guard.honeypotRef,
									...honeypotFieldProps
								}),
								/* @__PURE__ */ jsx(Field, {
									label: "Full name",
									name: "name",
									placeholder: "Jane Patel"
								}),
								/* @__PURE__ */ jsx(Field, {
									label: "Work email",
									name: "email",
									type: "email",
									placeholder: "jane@hotelco.com"
								}),
								/* @__PURE__ */ jsx(Field, {
									label: "Company",
									name: "company",
									placeholder: "Hotel Co."
								}),
								/* @__PURE__ */ jsx(Field, {
									label: "Phone",
									name: "phone",
									type: "tel",
									placeholder: "(555) 123-4567"
								}),
								/* @__PURE__ */ jsx("div", {
									className: "sm:col-span-2",
									children: /* @__PURE__ */ jsx(Field, {
										label: "# of properties",
										name: "properties",
										type: "number",
										placeholder: "12",
										min: "1"
									})
								}),
								showMore ? /* @__PURE__ */ jsxs(Fragment, { children: [/* @__PURE__ */ jsx(Field, {
									label: "Your role",
									name: "role",
									placeholder: "VP of Operations"
								}), /* @__PURE__ */ jsx(Field, {
									label: "Current PMS (optional)",
									name: "pms",
									placeholder: "Opera, Choice Advantage, etc."
								})] }) : /* @__PURE__ */ jsx("button", {
									type: "button",
									onClick: () => setShowMore(true),
									className: "text-left text-xs font-semibold text-accent hover:underline sm:col-span-2",
									children: "+ Add role & current PMS (optional)"
								}),
								/* @__PURE__ */ jsx(Button, {
									type: "submit",
									size: "lg",
									disabled: submitting,
									className: "mt-2 bg-cta hover:opacity-90 sm:col-span-2",
									children: submitting ? /* @__PURE__ */ jsxs(Fragment, { children: [/* @__PURE__ */ jsx(Loader2, { className: "mr-1.5 h-4 w-4 animate-spin" }), " Submitting…"] }) : "Start my 90-day free trial"
								}),
								/* @__PURE__ */ jsxs("div", {
									className: "flex flex-col items-center gap-2 sm:col-span-2",
									children: [/* @__PURE__ */ jsx("p", {
										className: "text-xs text-muted-foreground",
										children: "No credit card required. We'll never share your information."
									}), /* @__PURE__ */ jsx(Link, {
										to: "/features",
										onClick: () => setOpen(false),
										className: "text-xs font-semibold text-accent hover:underline",
										children: "Not ready? Watch the 2-min product tour →"
									})]
								})
							]
						})
					] })
				})
			]
		})
	});
}
function Field({ label, name, type = "text", placeholder, min }) {
	return /* @__PURE__ */ jsxs("div", {
		className: "flex flex-col gap-1.5",
		children: [/* @__PURE__ */ jsx(Label, {
			htmlFor: name,
			className: "text-xs font-medium text-muted-foreground",
			children: label
		}), /* @__PURE__ */ jsx(Input, {
			id: name,
			name,
			type,
			placeholder,
			min
		})]
	});
}
//#endregion
export { TrialModal };
