import { createHmac, randomBytes, timingSafeEqual } from "node:crypto";

export const GATEWAY_CLIENT_COOKIE = "neetpg_client";
export const GATEWAY_CLIENT_HEADER = "X-Clarity-Client-Identity";

const CLIENT_ID_PATTERN = /^[0-9a-f]{32}$/;
const SIGNATURE_PATTERN = /^[A-Za-z0-9_-]{43}$/;
const MAX_AGE_SECONDS = 60 * 60 * 24 * 365;
const KNOWN_PLACEHOLDERS = new Set([
  "local-compose-only-gateway-client-identity-secret-change-in-production",
  "replace-with-an-independent-32-byte-or-longer-secret",
]);

export class GatewayIdentityConfigurationError extends Error {}

function gatewaySecret() {
  const secret = process.env.GATEWAY_CLIENT_IDENTITY_SECRET?.trim() ?? "";
  if (Buffer.byteLength(secret, "utf8") >= 32 && !KNOWN_PLACEHOLDERS.has(secret)) {
    return secret;
  }
  if (process.env.NODE_ENV === "production") {
    throw new GatewayIdentityConfigurationError(
      "The server-only gateway client identity secret is not configured.",
    );
  }
  return null;
}

function signature(secret: string, context: "cookie" | "header", clientId: string) {
  return createHmac("sha256", secret)
    .update(`${context}:v1:${clientId}`, "utf8")
    .digest("base64url");
}

function signaturesMatch(left: string, right: string) {
  const leftBytes = Buffer.from(left, "ascii");
  const rightBytes = Buffer.from(right, "ascii");
  return leftBytes.length === rightBytes.length && timingSafeEqual(leftBytes, rightBytes);
}

function verifiedCookieClientId(value: string | null, secret: string) {
  if (!value || value.length > 128) return null;
  const [version, clientId, providedSignature, ...extra] = value.split(".");
  if (
    extra.length > 0 ||
    version !== "v1" ||
    !CLIENT_ID_PATTERN.test(clientId ?? "") ||
    !SIGNATURE_PATTERN.test(providedSignature ?? "")
  ) {
    return null;
  }
  const expected = signature(secret, "cookie", clientId);
  return signaturesMatch(providedSignature, expected) ? clientId : null;
}

function identityCookie(value: string, secure: boolean) {
  return `${GATEWAY_CLIENT_COOKIE}=${value}; HttpOnly; SameSite=Lax; Path=/; Max-Age=${MAX_AGE_SECONDS}${secure ? "; Secure" : ""}`;
}

export function gatewayClientIdentity(cookieValue: string | null, secure: boolean) {
  const secret = gatewaySecret();
  if (!secret) return { headerValue: null, setCookie: null };

  const verifiedClientId = verifiedCookieClientId(cookieValue, secret);
  const clientId = verifiedClientId ?? randomBytes(16).toString("hex");
  const headerValue = `v1.${clientId}.${signature(secret, "header", clientId)}`;
  const cookieValueToSet = `v1.${clientId}.${signature(secret, "cookie", clientId)}`;
  return {
    headerValue,
    setCookie: verifiedClientId ? null : identityCookie(cookieValueToSet, secure),
  };
}
