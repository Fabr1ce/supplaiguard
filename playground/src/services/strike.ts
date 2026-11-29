/** A lightning strike is a one-off event the page listens for. Buttons call `strike()`; LightningStrike renders it. */
export const STRIKE_EVENT = "sg-strike";

export function strike(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new CustomEvent(STRIKE_EVENT));
}

/** Delay of each follow-up flash after the first, in ms. Two flashes in under a second is below the 3 per second limit. */
export const STRIKE_FLASH_MS = [0, 260];
export const STRIKE_TOTAL_MS = 1200;
