/**
 * Motion utilities — respects user's reduced motion preference.
 *
 * v3.3: Provides prefers-reduced-motion detection for accessibility.
 *
 * Usage:
 *   import { useReducedMotion, getAnimationClass } from "@/utils/motion";
 *   const reduced = useReducedMotion();
 *   <div className={getAnimationClass(reduced)}>...</div>
 */
import { useState, useEffect } from "react";

/**
 * Hook to detect user's reduced motion preference.
 */
export function useReducedMotion(): boolean {
  const [reduced, setReduced] = useState(() => {
    if (typeof window === "undefined") return false;
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  });

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    const handler = (e: MediaQueryListEvent) => setReduced(e.matches);
    mq.addEventListener("change", handler);
    return () => mq.removeEventListener("change", handler);
  }, []);

  return reduced;
}

/**
 * Get animation class based on reduced motion preference.
 * Returns empty string if user prefers reduced motion.
 */
export function getAnimationClass(reduced: boolean, animationClass: string): string {
  return reduced ? "" : animationClass;
}
