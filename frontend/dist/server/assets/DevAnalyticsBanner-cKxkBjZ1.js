import { useState } from "react";
import "react/jsx-runtime";
import "lucide-react";
//#region src/components/site/DevAnalyticsBanner.tsx
/**
* Visible warning shown in dev/preview when VITE_ANALYTICS_ENDPOINT is unset.
* Hidden in production builds. See docs/DEVELOPER_HANDOFF_ANALYTICS.md
*/
function DevAnalyticsBanner() {
	const [dismissed, setDismissed] = useState(false);
	return null;
}
//#endregion
export { DevAnalyticsBanner };
