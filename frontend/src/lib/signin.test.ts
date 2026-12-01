import { describe, expect, it } from "vitest";

import { safeRedirect } from "./signin";

describe("safeRedirect", () => {
  const origin = "https://bridgeday.app";

  it("keeps our own paths", () => {
    expect(safeRedirect("/join/abc", origin)).toBe("/join/abc");
    expect(safeRedirect("https://bridgeday.app/plan?x=1", origin)).toBe("/plan?x=1");
  });

  it("sends anything else home", () => {
    expect(safeRedirect(null, origin)).toBe("/");
    expect(safeRedirect("https://evil.example/plan", origin)).toBe("/");
    expect(safeRedirect("//evil.example", origin)).toBe("/");
    expect(safeRedirect("/\\evil.example", origin)).toBe("/");
    expect(safeRedirect("javascript:alert(1)", origin)).toBe("/");
  });
});
