import { describe, expect, it, vi } from "vitest";
import demos from "../data/demos.json";
import { STRIKE_EVENT, STRIKE_FLASH_MS, STRIKE_TOTAL_MS, strike } from "./strike";

describe("strike", () => {
  it("dispatches the strike event on window", () => {
    const g = globalThis as unknown as { window?: EventTarget };
    const target = new EventTarget();
    g.window = target;
    const fn = vi.fn();
    target.addEventListener(STRIKE_EVENT, fn);
    strike();
    expect(fn).toHaveBeenCalledTimes(1);
    delete g.window;
  });
  it("does nothing without a window", () => {
    expect(() => strike()).not.toThrow();
  });
  it("keeps flashes under 3 per second", () => {
    expect(STRIKE_FLASH_MS.length / (STRIKE_TOTAL_MS / 1000)).toBeLessThan(3);
  });
});

describe("demo order", () => {
  it("lists Ledgerlight fourth", () => {
    expect((demos as { id: string }[])[3].id).toBe("ledgerlight");
  });
});
