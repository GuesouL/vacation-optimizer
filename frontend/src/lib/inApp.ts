/**
 * Are we running inside the BridgeDay iPhone app?
 *
 * The app (ios-app/, Capacitor) loads the real website in a built-in browser view and
 * adds "BridgeDayApp/<version>" to the browser's user agent, the line every browser
 * sends to say what it is. So the website can check that one string, like a shop
 * reading the badge on a uniform, without any app-specific code on the page.
 */
export function inIosApp(userAgent: string = typeof navigator === "undefined" ? "" : navigator.userAgent): boolean {
  return /\bBridgeDayApp\/\d/.test(userAgent);
}
