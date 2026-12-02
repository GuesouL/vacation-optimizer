import { describe, expect, it } from "vitest";

import { inIosApp } from "./inApp";

const SAFARI =
  "Mozilla/5.0 (iPhone; CPU iPhone OS 19_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/19.1 Mobile/15E148 Safari/604.1";

describe("inIosApp", () => {
  it("spots the app's user agent tag", () => {
    expect(inIosApp(`${SAFARI} BridgeDayApp/1.0`)).toBe(true);
  });
  it("is false in Safari and other browsers", () => {
    expect(inIosApp(SAFARI)).toBe(false);
    expect(inIosApp("")).toBe(false);
  });
  it("needs the version, so a page title like 'BridgeDayApp' can't fake it", () => {
    expect(inIosApp(`${SAFARI} BridgeDayApp`)).toBe(false);
  });
});
