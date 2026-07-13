export const dynamic = "force-dynamic";

export function GET() {
  return Response.json(
    { ai_consent_version: process.env.AI_CONSENT_VERSION ?? "2026-07" },
    { headers: { "Cache-Control": "no-store" } },
  );
}
