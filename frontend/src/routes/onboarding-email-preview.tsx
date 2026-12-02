import { createFileRoute } from "@tanstack/react-router";
import previewHtml from "../../public/onboarding-email-preview.html?raw";

export const Route = createFileRoute("/onboarding-email-preview")({
  component: OnboardingEmailPreviewPage,
  head: () => ({
    meta: [
      { title: "Innrly Onboarding Email Preview" },
      { name: "robots", content: "noindex, nofollow" },
    ],
  }),
});

function OnboardingEmailPreviewPage() {
  return (
    <iframe
      title="Innrly onboarding email preview"
      srcDoc={previewHtml}
      style={{
        width: "100%",
        height: "100vh",
        border: 0,
        display: "block",
        background: "#f8fafc",
      }}
    />
  );
}
