import { t as cn } from "./utils-C_uf36nf.js";
import { Fragment, jsx, jsxs } from "react/jsx-runtime";
import { AlertTriangle, Building2, CheckCircle2, CreditCard, FileText, Receipt } from "lucide-react";
//#region src/components/site/Wordmark.tsx
/**
* Innrly wordmark — inlined SVG so the "innrly" letterforms inherit
* currentColor (dark on light bg, light on dark bg) while the "i" mark
* keeps its blue→cyan brand gradient.
*/
function Wordmark({ className, size = "md" }) {
	const width = size === "sm" ? 92 : size === "lg" ? 150 : 118;
	return /* @__PURE__ */ jsxs("svg", {
		role: "img",
		"aria-label": "Innrly",
		viewBox: "430 355 600 320",
		width,
		height: Math.round(width * .533),
		className: cn("block h-auto max-w-full", className),
		style: { width: `${width}px` },
		fill: "none",
		xmlns: "http://www.w3.org/2000/svg",
		children: [
			/* @__PURE__ */ jsx("title", { children: "Innrly" }),
			/* @__PURE__ */ jsx("path", {
				d: "M992.597 500H1024.39L955.387 615.5H925.387L946.887 579L921.387 500H951.469L965.887 552L992.597 500Z",
				fill: "currentColor"
			}),
			/* @__PURE__ */ jsx("path", {
				d: "M901.887 583H874.387L892.387 468H919.887L901.887 583Z",
				fill: "currentColor"
			}),
			/* @__PURE__ */ jsx("path", {
				d: "M812.387 499.301L839.134 499.301L837.721 523.424L828.387 583L800.387 583L812.387 499.301ZM874.012 524.972C872.123 524.354 870.039 523.934 867.76 523.71C861.777 523.121 856.421 524.131 851.693 526.739C847.021 529.352 843.173 533.098 840.148 537.977C837.186 542.807 833.361 549.743 832.387 555.847L827.524 552.666C828.488 546.13 829.988 539.7 832.023 533.376C834.064 527 836.809 521.285 840.257 516.233C843.761 511.186 848.115 507.301 853.317 504.578C858.577 501.861 864.881 500.863 872.232 501.586C873.029 501.665 873.821 501.797 874.607 501.982C875.398 502.114 876.159 502.269 876.887 502.449L874.012 524.972Z",
				fill: "currentColor"
			}),
			/* @__PURE__ */ jsx("path", {
				d: "M608.886 583L580.386 583L594.387 500L624.61 500L622.267 517.415L608.886 583ZM683.658 537.422L674.386 583L646.386 583L654.302 538.2C654.969 533.989 654.257 530.67 652.165 528.244C650.083 525.756 646.844 524.164 642.447 523.468C636.998 522.605 632.232 523.437 628.15 525.964C624.129 528.501 620.027 533.252 617.827 539.124L616.527 526.599C618.037 519.474 620.664 513.511 624.408 508.708C628.162 503.843 632.685 500.338 637.976 498.192C643.329 496.057 649.102 495.479 655.295 496.46C661.797 497.49 667.342 499.955 671.93 503.856C676.589 507.704 679.983 512.527 682.112 518.323C684.241 524.12 684.757 530.486 683.658 537.422Z",
				fill: "currentColor"
			}),
			/* @__PURE__ */ jsx("path", {
				d: "M717.886 583L689.386 583L703.555 499.994L733.386 500L731.267 517.142L717.886 583ZM792.658 537.149L783.386 583L755.386 583L763.302 537.927C763.969 533.716 763.257 530.398 761.165 527.972C759.083 525.483 755.844 523.891 751.447 523.195C745.998 522.332 741.232 523.164 737.15 525.691C733.129 528.229 729.027 532.979 726.827 538.852L725.527 526.326C727.037 519.202 729.663 513.238 733.408 508.435C737.162 503.57 741.684 500.065 746.976 497.92C752.329 495.784 758.102 495.206 764.295 496.187C770.797 497.217 776.342 499.682 780.93 503.583C785.589 507.432 788.983 512.254 791.112 518.051C793.241 523.847 793.756 530.213 792.658 537.149Z",
				fill: "currentColor"
			}),
			/* @__PURE__ */ jsx("ellipse", {
				cx: "528.282",
				cy: "409.255",
				rx: "54.08",
				ry: "42.27",
				transform: "rotate(-14 528.282 409.255)",
				fill: "url(#wm_g0)"
			}),
			/* @__PURE__ */ jsx("path", {
				d: "M467.02 436.397C467.826 442.328 486.752 462.558 501.104 465.429C526.104 470.429 561.233 475.429 557.353 497.44C554.407 514.146 540.533 606.879 532.852 650.44C531.387 661.553 521.913 669.859 510.704 669.859L460.077 669.859C443.356 669.859 430.594 655.121 432.763 638.727L432.733 638.724L467.02 436.397Z",
				fill: "url(#wm_g1)"
			}),
			/* @__PURE__ */ jsx("path", {
				d: "M467.02 436.397C467.826 442.328 486.752 462.558 501.104 465.429C526.104 470.429 561.233 475.429 557.353 497.44C554.407 514.146 540.533 606.879 532.852 650.44C531.387 661.553 521.913 669.859 510.704 669.859L460.077 669.859C443.356 669.859 430.594 655.121 432.763 638.727L432.733 638.724L467.02 436.397Z",
				fill: "url(#wm_g2)",
				fillOpacity: "0.9"
			}),
			/* @__PURE__ */ jsxs("defs", { children: [
				/* @__PURE__ */ jsxs("linearGradient", {
					id: "wm_g0",
					x1: "514.845",
					y1: "397.912",
					x2: "538.371",
					y2: "460.74",
					gradientUnits: "userSpaceOnUse",
					children: [
						/* @__PURE__ */ jsx("stop", { stopColor: "#2742DB" }),
						/* @__PURE__ */ jsx("stop", {
							offset: "0.575",
							stopColor: "#1481D9"
						}),
						/* @__PURE__ */ jsx("stop", {
							offset: "1",
							stopColor: "#00C4D6"
						})
					]
				}),
				/* @__PURE__ */ jsxs("linearGradient", {
					id: "wm_g1",
					x1: "480",
					y1: "538",
					x2: "545.064",
					y2: "485.458",
					gradientUnits: "userSpaceOnUse",
					children: [
						/* @__PURE__ */ jsx("stop", { stopColor: "#2742DB" }),
						/* @__PURE__ */ jsx("stop", {
							offset: "0.617",
							stopColor: "#1385D8"
						}),
						/* @__PURE__ */ jsx("stop", {
							offset: "1",
							stopColor: "#00C4D6"
						})
					]
				}),
				/* @__PURE__ */ jsxs("linearGradient", {
					id: "wm_g2",
					x1: "477",
					y1: "581.5",
					x2: "504.201",
					y2: "665.762",
					gradientUnits: "userSpaceOnUse",
					children: [
						/* @__PURE__ */ jsx("stop", {
							stopColor: "#2742DB",
							stopOpacity: "0.32"
						}),
						/* @__PURE__ */ jsx("stop", {
							offset: "0.5",
							stopColor: "#1383D8",
							stopOpacity: "0.66"
						}),
						/* @__PURE__ */ jsx("stop", {
							offset: "1",
							stopColor: "#00C4D6"
						})
					]
				})
			] })
		]
	});
}
//#endregion
//#region src/components/site/HeroNightAudit.tsx
/**
* Hero scene: "Live Night Audit"
* Rows fly in from the left → pulled into a glowing central orb →
* split into two output lanes (✅ Auto-cleared / ⚠️ Flagged for human).
* A live counter at the bottom climbs $0 → $412 and 0 → 11 hrs.
* Pure SVG + CSS animations. No deps.
*/
function HeroNightAudit() {
	return /* @__PURE__ */ jsxs("div", {
		className: "relative mx-auto h-full w-full",
		children: [
			/* @__PURE__ */ jsx("style", { children: `
        @keyframes na-fly-in {
          0% { transform: translateX(-35%); opacity: 0; }
          15% { transform: translateX(0); opacity: 1; }
          55% { transform: translateX(0); opacity: 1; }
          70% { transform: translateX(40%) scale(0.6); opacity: 0; }
          100% { transform: translateX(40%) scale(0.6); opacity: 0; }
        }
        @keyframes na-fly-out-ok {
          0%, 55% { transform: translateX(-40%) scale(0.4); opacity: 0; }
          70% { transform: translateX(0) scale(1); opacity: 1; }
          95% { transform: translateX(0) scale(1); opacity: 1; }
          100% { transform: translateX(20%); opacity: 0; }
        }
        @keyframes na-fly-out-flag {
          0%, 60% { transform: translateX(-40%) scale(0.4); opacity: 0; }
          75% { transform: translateX(0) scale(1); opacity: 1; }
          100% { transform: translateX(0) scale(1); opacity: 1; }
        }
        @keyframes na-orb-pulse {
          0%, 100% { transform: scale(1); filter: brightness(1); }
          50% { transform: scale(1.06); filter: brightness(1.3); }
        }
        @keyframes na-ring-spin {
          to { transform: rotate(360deg); }
        }
        @keyframes na-aurora-spin {
          from { transform: translate(-50%, -50%) rotate(0deg); }
          to { transform: translate(-50%, -50%) rotate(360deg); }
        }
        @keyframes na-bloom-pulse {
          0%, 100% { transform: translate(-50%, -50%) scale(1); opacity: 0.55; }
          50% { transform: translate(-50%, -50%) scale(1.18); opacity: 0.85; }
        }
        @keyframes na-count-money {
          0% { content: "$0"; }
          25% { content: "$118"; }
          50% { content: "$246"; }
          75% { content: "$340"; }
          100% { content: "$412"; }
        }
        @keyframes na-pulse-ring {
          0% { transform: scale(0.3); opacity: 0.8; }
          100% { transform: scale(2.4); opacity: 0; }
        }
        @keyframes na-scan {
          0% { transform: translateY(-20px); opacity: 0; }
          10%, 90% { opacity: 0.5; }
          100% { transform: translateY(440px); opacity: 0; }
        }
        @keyframes na-chip-float {
          0%, 100% { transform: translateY(0); }
          50% { transform: translateY(-6px); }
        }
        .na-orb-wrap:hover .na-aurora { animation-duration: 4s !important; }
        .na-orb-wrap:hover .na-bloom { animation-duration: 1.8s !important; }
      ` }),
			/* @__PURE__ */ jsx("div", {
				className: "absolute -inset-10 -z-10 bg-cta opacity-20 blur-3xl lg:-inset-16",
				"aria-hidden": true
			}),
			/* @__PURE__ */ jsx("div", {
				className: "relative h-full overflow-hidden bg-transparent",
				children: /* @__PURE__ */ jsxs("div", {
					className: "na-orb-wrap group relative h-full min-h-[640px] lg:min-h-[760px]",
					children: [
						/* @__PURE__ */ jsx("div", {
							className: "na-bloom pointer-events-none absolute left-[48%] top-1/2",
							style: {
								width: "clamp(200px, 18vw, 320px)",
								height: "clamp(200px, 18vw, 320px)",
								transform: "translate(-50%, -50%)",
								background: "radial-gradient(circle, oklch(0.78 0.14 195 / 0.55) 0%, oklch(0.62 0.22 260 / 0.35) 30%, oklch(0.55 0.20 300 / 0.18) 55%, transparent 75%)",
								filter: "blur(30px)",
								animation: "na-bloom-pulse 4s ease-in-out infinite",
								transition: "filter 0.6s ease"
							},
							"aria-hidden": true
						}),
						/* @__PURE__ */ jsx("div", {
							className: "na-aurora pointer-events-none absolute left-[48%] top-1/2",
							style: {
								width: "clamp(150px, 13vw, 220px)",
								height: "clamp(150px, 13vw, 220px)",
								transform: "translate(-50%, -50%)",
								borderRadius: "9999px",
								background: "conic-gradient(from 0deg, oklch(0.82 0.16 195), oklch(0.62 0.22 260), oklch(0.65 0.22 310), oklch(0.85 0.16 85), oklch(0.74 0.17 155), oklch(0.82 0.16 195))",
								WebkitMaskImage: "radial-gradient(circle, transparent 56%, black 60%, black 78%, transparent 84%)",
								maskImage: "radial-gradient(circle, transparent 56%, black 60%, black 78%, transparent 84%)",
								animation: "na-aurora-spin 14s linear infinite",
								filter: "blur(2px) saturate(1.1)",
								opacity: .9,
								transition: "filter 0.6s ease"
							},
							"aria-hidden": true
						}),
						/* @__PURE__ */ jsxs("svg", {
							className: "absolute inset-0 h-full w-full opacity-[0.08]",
							"aria-hidden": true,
							children: [/* @__PURE__ */ jsx("defs", { children: /* @__PURE__ */ jsx("pattern", {
								id: "na-grid",
								width: "28",
								height: "28",
								patternUnits: "userSpaceOnUse",
								children: /* @__PURE__ */ jsx("path", {
									d: "M 28 0 L 0 0 0 28",
									fill: "none",
									stroke: "currentColor",
									strokeWidth: "0.5"
								})
							}) }), /* @__PURE__ */ jsx("rect", {
								width: "100%",
								height: "100%",
								fill: "url(#na-grid)"
							})]
						}),
						/* @__PURE__ */ jsxs("svg", {
							className: "absolute inset-0 h-full w-full",
							viewBox: "0 0 100 100",
							preserveAspectRatio: "none",
							"aria-hidden": true,
							children: [
								/* @__PURE__ */ jsx("defs", { children: /* @__PURE__ */ jsxs("linearGradient", {
									id: "na-beam",
									x1: "0",
									x2: "1",
									children: [
										/* @__PURE__ */ jsx("stop", {
											offset: "0%",
											stopColor: "oklch(0.78 0.14 195)",
											stopOpacity: "0"
										}),
										/* @__PURE__ */ jsx("stop", {
											offset: "50%",
											stopColor: "oklch(0.78 0.14 195)",
											stopOpacity: "0.7"
										}),
										/* @__PURE__ */ jsx("stop", {
											offset: "100%",
											stopColor: "oklch(0.78 0.14 195)",
											stopOpacity: "0"
										})
									]
								}) }),
								[
									11,
									22,
									33,
									44,
									55,
									66,
									77
								].map((y, i) => /* @__PURE__ */ jsx("line", {
									x1: "20",
									y1: y,
									x2: "48",
									y2: "50",
									stroke: "url(#na-beam)",
									strokeWidth: "1.5",
									vectorEffect: "non-scaling-stroke"
								}, `in-${i}`)),
								[
									19,
									30,
									70,
									78
								].map((y, i) => /* @__PURE__ */ jsx("line", {
									x1: "48",
									y1: "50",
									x2: "80",
									y2: y,
									stroke: "url(#na-beam)",
									strokeWidth: "1.5",
									vectorEffect: "non-scaling-stroke"
								}, `out-${i}`))
							]
						}),
						/* @__PURE__ */ jsx(BeamParticles, {}),
						[
							0,
							1.2,
							2.4
						].map((d, i) => /* @__PURE__ */ jsx("div", {
							className: "pointer-events-none absolute left-[48%] top-1/2 rounded-full border",
							style: {
								width: "clamp(120px, 11vw, 180px)",
								height: "clamp(120px, 11vw, 180px)",
								marginLeft: "calc(-1 * clamp(120px, 11vw, 180px) / 2)",
								marginTop: "calc(-1 * clamp(120px, 11vw, 180px) / 2)",
								borderColor: "oklch(0.78 0.14 195 / 0.6)",
								animation: `na-pulse-ring 3.6s ease-out ${d}s infinite`
							},
							"aria-hidden": true
						}, `pulse-${i}`)),
						/* @__PURE__ */ jsx("div", {
							className: "pointer-events-none absolute left-[48%] top-1/2 rounded-full",
							style: {
								width: "clamp(130px, 11.5vw, 190px)",
								height: "clamp(130px, 11.5vw, 190px)",
								transform: "translate(-50%, -50%)",
								background: "oklch(0.16 0.04 250)",
								boxShadow: "0 0 0 1px oklch(0.82 0.16 195 / 0.5), inset 0 0 0 6px oklch(0.18 0.04 250), inset 0 0 0 7px oklch(0.62 0.22 260 / 0.35)"
							},
							"aria-hidden": true
						}),
						/* @__PURE__ */ jsx("div", {
							className: "pointer-events-none absolute inset-x-0 top-0 h-12",
							style: {
								background: "linear-gradient(180deg, transparent 0%, oklch(0.78 0.14 195 / 0.18) 50%, transparent 100%)",
								animation: "na-scan 5s linear infinite"
							}
						}),
						/* @__PURE__ */ jsxs("div", {
							className: "pointer-events-none absolute left-[48%] top-1/2 -translate-x-1/2 -translate-y-1/2 text-center text-foreground",
							children: [/* @__PURE__ */ jsx(Wordmark, {
								size: "sm",
								className: "mx-auto"
							}), /* @__PURE__ */ jsx("div", {
								className: "mt-1 text-[10px] text-muted-foreground lg:text-sm",
								children: "Automating"
							})]
						}),
						/* @__PURE__ */ jsx("div", {
							className: "absolute bottom-[22%] left-4 top-[8%] flex w-[clamp(11rem,18vw,18rem)] flex-col justify-between lg:left-8",
							children: inputs.map((r, i) => /* @__PURE__ */ jsxs("div", {
								className: "flex items-center gap-2 rounded-lg border border-border/60 bg-surface/90 px-2.5 py-1.5 backdrop-blur lg:gap-3 lg:rounded-xl lg:px-4 lg:py-3",
								style: { animation: `na-fly-in 6s ${i * .85}s ease-out infinite both` },
								children: [
									/* @__PURE__ */ jsx(r.icon, { className: "h-3.5 w-3.5 shrink-0 text-accent lg:h-5 lg:w-5" }),
									/* @__PURE__ */ jsxs("div", {
										className: "min-w-0 leading-tight",
										children: [/* @__PURE__ */ jsx("div", {
											className: "truncate text-[10px] font-semibold text-foreground lg:text-base",
											children: r.label
										}), /* @__PURE__ */ jsx("div", {
											className: "truncate text-[9px] text-muted-foreground lg:text-sm",
											children: r.sub
										})]
									}),
									/* @__PURE__ */ jsx("div", {
										className: "ml-auto text-[10px] font-bold text-foreground lg:text-base",
										children: r.amt
									})
								]
							}, i))
						}),
						/* @__PURE__ */ jsxs("div", {
							className: "absolute right-4 top-[14%] w-[clamp(11rem,18vw,18rem)] lg:right-8",
							children: [/* @__PURE__ */ jsxs("div", {
								className: "mb-2 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-success lg:mb-4 lg:text-base",
								children: [/* @__PURE__ */ jsx(CheckCircle2, { className: "h-3 w-3 lg:h-5 lg:w-5" }), " Auto-cleared"]
							}), /* @__PURE__ */ jsx("div", {
								className: "space-y-2 lg:space-y-4",
								children: cleared.map((r, i) => /* @__PURE__ */ jsxs("div", {
									className: "flex items-center gap-2 rounded-lg border border-success/30 bg-success/5 px-2.5 py-2 lg:gap-3 lg:rounded-xl lg:px-4 lg:py-4",
									style: { animation: `na-fly-out-ok 6s ${i * 1.5 + .4}s ease-out infinite both` },
									children: [/* @__PURE__ */ jsx(CheckCircle2, { className: "h-3.5 w-3.5 shrink-0 text-success lg:h-5 lg:w-5" }), /* @__PURE__ */ jsxs("div", {
										className: "min-w-0 leading-tight",
										children: [/* @__PURE__ */ jsx("div", {
											className: "truncate text-[10px] font-semibold text-foreground lg:text-base",
											children: r.label
										}), /* @__PURE__ */ jsx("div", {
											className: "truncate text-[9px] text-success lg:text-sm",
											children: "Cleared"
										})]
									})]
								}, i))
							})]
						}),
						/* @__PURE__ */ jsxs("div", {
							className: "absolute bottom-[17%] right-4 w-[clamp(11rem,18vw,18rem)] lg:right-8",
							children: [/* @__PURE__ */ jsxs("div", {
								className: "mb-2 flex items-center gap-1.5 text-[10px] font-bold uppercase tracking-wider text-destructive lg:mb-4 lg:text-base",
								children: [/* @__PURE__ */ jsx(AlertTriangle, { className: "h-3 w-3 lg:h-5 lg:w-5" }), " Flagged for human"]
							}), /* @__PURE__ */ jsx("div", {
								className: "space-y-2 lg:space-y-4",
								children: flagged.map((r, i) => /* @__PURE__ */ jsx("div", {
									className: "rounded-lg border border-destructive/40 bg-destructive/10 px-2.5 py-2 lg:rounded-xl lg:px-4 lg:py-4",
									style: { animation: `na-fly-out-flag 6s ${i * 1.5 + .8}s ease-out infinite both` },
									children: /* @__PURE__ */ jsxs("div", {
										className: "flex items-center gap-2 lg:gap-3",
										children: [
											/* @__PURE__ */ jsx(AlertTriangle, { className: "h-3.5 w-3.5 shrink-0 text-destructive lg:h-5 lg:w-5" }),
											/* @__PURE__ */ jsxs("div", {
												className: "min-w-0 leading-tight",
												children: [/* @__PURE__ */ jsx("div", {
													className: "truncate text-[10px] font-semibold text-foreground lg:text-base",
													children: r.label
												}), /* @__PURE__ */ jsx("div", {
													className: "truncate text-[9px] text-muted-foreground lg:text-sm",
													children: r.sub
												})]
											}),
											/* @__PURE__ */ jsx("div", {
												className: "ml-auto text-[10px] font-bold text-accent lg:text-base",
												children: r.amt
											})
										]
									})
								}, i))
							})]
						}),
						/* @__PURE__ */ jsx("div", {
							className: "absolute bottom-6 left-1/2 -translate-x-1/2 rounded-full border border-accent/30 bg-surface/95 px-4 py-2 shadow-lg backdrop-blur lg:bottom-10 lg:px-8 lg:py-4",
							children: /* @__PURE__ */ jsxs("div", {
								className: "flex items-center gap-4 text-[11px] font-medium lg:gap-8 lg:text-xl",
								children: [
									/* @__PURE__ */ jsxs("div", {
										className: "flex items-center gap-1.5",
										children: [/* @__PURE__ */ jsx("span", {
											className: "text-muted-foreground",
											children: "Loss prevented"
										}), /* @__PURE__ */ jsx(CountUp, {
											end: 412,
											prefix: "$"
										})]
									}),
									/* @__PURE__ */ jsx("span", {
										className: "text-border",
										children: "|"
									}),
									/* @__PURE__ */ jsxs("div", {
										className: "flex items-center gap-1.5",
										children: [/* @__PURE__ */ jsx("span", {
											className: "text-muted-foreground",
											children: "Hours saved"
										}), /* @__PURE__ */ jsx(CountUp, {
											end: 11,
											suffix: " hrs"
										})]
									})
								]
							})
						})
					]
				})
			})
		]
	});
}
var inputs = [
	{
		icon: Building2,
		label: "Opera PMS feed",
		sub: "Folio sync",
		amt: "148"
	},
	{
		icon: Receipt,
		label: "OTA commission",
		sub: "Booking.com",
		amt: "74"
	},
	{
		icon: CreditCard,
		label: "Vendor invoice",
		sub: "Sysco #1284",
		amt: "1,284"
	},
	{
		icon: FileText,
		label: "Folio #4421",
		sub: "Tax variance",
		amt: "92"
	},
	{
		icon: Building2,
		label: "Marriott PMS",
		sub: "Night close",
		amt: "326"
	},
	{
		icon: Receipt,
		label: "Expedia recon",
		sub: "Comm sweep",
		amt: "212"
	},
	{
		icon: CreditCard,
		label: "Amex feed",
		sub: "Card recon",
		amt: "894"
	}
];
var cleared = [{ label: "PMS → GL posted" }, { label: "Vendor inv. matched" }];
var flagged = [{
	label: "Tax mismatch · #4421",
	sub: "Folio variance",
	amt: "$92"
}, {
	label: "Duplicate OTA fee",
	sub: "Booking.com",
	amt: "$74"
}];
function CountUp({ end, prefix = "", suffix = "" }) {
	const steps = 5;
	const id = `cu-${prefix}${end}${suffix}`.replace(/\W/g, "");
	return /* @__PURE__ */ jsxs(Fragment, { children: [/* @__PURE__ */ jsx("style", { children: `
        @keyframes ${id} {
          ${Array.from({ length: 6 }, (_, i) => Math.round(end * i / steps)).map((v, i) => `${(i / steps * 100).toFixed(2)}% { content: "${prefix}${v.toLocaleString()}${suffix}"; }`).join("\n")}
        }
        .${id}::after {
          content: "${prefix}0${suffix}";
          animation: ${id} 6s steps(1) infinite;
        }
      ` }), /* @__PURE__ */ jsx("span", { className: `${id} font-bold text-accent` })] });
}
function BeamParticles() {
	const inputs = [
		11,
		22,
		33,
		44,
		55,
		66,
		77
	];
	const outputs = [
		19,
		30,
		70,
		78
	];
	const beams = [...inputs.map((y, i) => ({
		key: `i${i}`,
		x1: 20,
		y1: y,
		x2: 48,
		y2: 50,
		delay: i * .75,
		color: "oklch(0.82 0.16 195)"
	})), ...outputs.map((y, i) => ({
		key: `o${i}`,
		x1: 48,
		y1: 50,
		x2: 80,
		y2: y,
		delay: i * 1 + .5,
		color: i < 2 ? "oklch(0.78 0.18 150)" : "oklch(0.72 0.20 30)"
	}))];
	return /* @__PURE__ */ jsxs(Fragment, { children: [/* @__PURE__ */ jsx("style", { children: beams.map((b) => `
        @keyframes na-particle-${b.key} {
          0% { left: ${b.x1}%; top: ${b.y1}%; opacity: 0; }
          15% { opacity: 1; }
          85% { opacity: 1; }
          100% { left: ${b.x2}%; top: ${b.y2}%; opacity: 0; }
        }
      `).join("\n") }), beams.map((b) => /* @__PURE__ */ jsx("div", {
		className: "pointer-events-none absolute rounded-full",
		style: {
			width: 8,
			height: 8,
			marginLeft: -4,
			marginTop: -4,
			background: b.color,
			boxShadow: `0 0 12px ${b.color}, 0 0 4px ${b.color}`,
			animation: `na-particle-${b.key} 4s ${b.delay}s ease-in-out infinite`
		},
		"aria-hidden": true
	}, b.key))] });
}
//#endregion
export { HeroNightAudit };
