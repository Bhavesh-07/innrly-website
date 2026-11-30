import { useState } from "react";
import "react/jsx-runtime";
import "lucide-react";
//#region src/components/site/DevLeadBanner.tsx
/**
* Loud, visible banner that appears at the top of the site whenever the
* lead-capture backend URL is not configured. Visible in dev AND preview/
* staging builds so the developer can't miss it. Hidden in production
* builds (NODE_ENV === "production") even if unset — that's a config bug
* we don't want shown to real visitors, but we want it screaming during
* handoff.
*
* See docs/DEVELOPER_HANDOFF_LEADS.md
*/
function DevLeadBanner() {
	const [dismissed, setDismissed] = useState(false);
	return null;
}
//#endregion
export { DevLeadBanner };
