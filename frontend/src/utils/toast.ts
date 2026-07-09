/**
 * Toast helper — convenience wrapper for showing toasts.
 *
 * v3.3: Provides easy-to-use toast notifications for mutation feedback.
 *
 * Usage:
 *   import { showToast } from "@/utils/toast";
 *   showToast("Ticket approved", "success");
 *   showToast("Failed to delete", "error");
 */
import { useUIStore } from "@/stores/uiStore";

type ToastType = "success" | "error" | "warning" | "info";

/** Standalone showToast — callable outside React components. */
export function showToast(message: string, type: ToastType = "info") {
  const state = useUIStore.getState();
  state.addToast({ message, type });
}

/**
 * Show a toast notification.
 * Must be called from within a React component or hook context.
 */
export function useShowToast() {
  const addToast = useUIStore((state) => state.addToast);

  return (message: string, type: ToastType = "info") => {
    addToast({ message, type });
  };
}
