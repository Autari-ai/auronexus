import { useEffect } from "react";

/**
 * Calls `onEscape` whenever the user presses Escape while this hook is mounted.
 * Mount in modal components so users can dismiss without reaching for the mouse.
 */
export function useEscape(onEscape: () => void, enabled: boolean = true): void {
  useEffect(() => {
    if (!enabled) return;
    function handler(e: KeyboardEvent) {
      if (e.key === "Escape") {
        e.preventDefault();
        onEscape();
      }
    }
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [onEscape, enabled]);
}
