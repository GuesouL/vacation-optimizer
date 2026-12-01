/**
 * Where to go after signing in. Auth.js passes `callbackUrl`, which anyone can put
 * in a link, so only our own pages are allowed: otherwise a crafted link could
 * sign you in and then send you to a look-alike site (an "open redirect").
 */
export function safeRedirect(callbackUrl: string | null, origin = globalThis.location?.origin ?? ""): string {
  if (!callbackUrl) return "/";
  if (callbackUrl.startsWith("/") && !callbackUrl.startsWith("//") && !callbackUrl.startsWith("/\\")) return callbackUrl;
  try {
    const url = new URL(callbackUrl);
    if (origin && url.origin === origin) return `${url.pathname}${url.search}${url.hash}`;
  } catch {
    // not a URL at all
  }
  return "/";
}
