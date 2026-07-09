import { useEffect, useRef, useState, useCallback } from "react";
import { cn } from "@/utils/cn";
import { useUIStore } from "@/stores/uiStore";
import { CheckCircle, XCircle, AlertTriangle, Info, X } from "lucide-react";

const icons = { success: CheckCircle, error: XCircle, warning: AlertTriangle, info: Info };
const colors = {
  success: "border-emerald-200 bg-emerald-50 text-emerald-700",
  error: "border-red-200 bg-red-50 text-red-700",
  warning: "border-amber-200 bg-amber-50 text-amber-700",
  info: "border-blue-200 bg-blue-50 text-blue-700",
};
const progressColors = {
  success: "bg-emerald-500/40",
  error: "bg-red-500/40",
  warning: "bg-amber-500/40",
  info: "bg-blue-500/40",
};
const AUTO_DISMISS_MS = 5000;

export function ToastContainer() {
  const { toasts, removeToast } = useUIStore();
  return (
    <div className="fixed bottom-6 right-6 z-[100] flex flex-col gap-2 max-w-sm w-full" aria-live="polite" role="region" aria-label="通知">
      {toasts.map((toast) => (
        <ToastItem key={toast.id} {...toast} onClose={() => removeToast(toast.id)} />
      ))}
    </div>
  );
}

interface ToastItemProps { type: "success" | "error" | "warning" | "info"; message: string; onClose: () => void; }

function ToastItem({ type, message, onClose }: ToastItemProps) {
  const Icon = icons[type];
  const [progress, setProgress] = useState(100);
  const [isHovered, setIsHovered] = useState(false);
  const startTimeRef = useRef(Date.now());
  const remainingRef = useRef(AUTO_DISMISS_MS);
  const animFrameRef = useRef<number>(0);

  const tick = useCallback(() => {
    if (isHovered) return;
    const elapsed = Date.now() - startTimeRef.current;
    const pct = Math.max(0, 100 - (elapsed / remainingRef.current) * 100);
    setProgress(pct);
    if (pct <= 0) { onClose(); return; }
    animFrameRef.current = requestAnimationFrame(tick);
  }, [isHovered, onClose]);

  useEffect(() => {
    if (isHovered) {
      const elapsed = Date.now() - startTimeRef.current;
      remainingRef.current = Math.max(0, remainingRef.current - elapsed);
      cancelAnimationFrame(animFrameRef.current);
      return;
    }
    startTimeRef.current = Date.now();
    animFrameRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(animFrameRef.current);
  }, [isHovered, tick]);

  return (
    <div
      className={cn("relative flex items-center gap-3 rounded-appleLg border px-4 py-3 shadow-md animate-slide-up overflow-hidden", colors[type])}
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
      role="alert"
    >
      <Icon className="h-4 w-4 shrink-0" />
      <p className="text-[13px] flex-1">{message}</p>
      <button onClick={onClose} className="ml-auto shrink-0 opacity-70 hover:opacity-100 transition-opacity" aria-label="关闭通知">
        <X className="h-3.5 w-3.5" />
      </button>
      <div className="absolute bottom-0 left-0 right-0 h-0.5 bg-black/5">
        <div className={cn("h-full transition-none", progressColors[type])} style={{ width: `${progress}%` }} />
      </div>
    </div>
  );
}
