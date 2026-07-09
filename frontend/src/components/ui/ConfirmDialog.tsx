import { useEffect, useRef } from "react";
import { cn } from "@/utils/cn";

interface ConfirmDialogProps {
  isOpen: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  variant?: "danger" | "warning" | "info";
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({ isOpen, title, message, confirmLabel = "确认", cancelLabel = "取消", variant = "danger", onConfirm, onCancel }: ConfirmDialogProps) {
  const confirmRef = useRef<HTMLButtonElement>(null);
  useEffect(() => { if (isOpen) confirmRef.current?.focus(); }, [isOpen]);
  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
      if (e.key === "Enter") onConfirm();
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onCancel, onConfirm]);

  if (!isOpen) return null;

  const variantStyles = {
    danger: "bg-red-600 hover:bg-red-700 text-white",
    warning: "bg-amber-500 hover:bg-amber-600 text-white",
    info: "bg-accent hover:bg-accent-hover text-white",
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm animate-fade-in">
      <div className="relative bg-bg-secondary rounded-appleXl border border-border shadow-xl max-w-md w-full mx-4 p-6 animate-scale-in">
        <h3 className="text-[15px] font-semibold text-text-primary mb-2">{title}</h3>
        <p className="text-[13px] text-text-secondary mb-6 leading-relaxed">{message}</p>
        <div className="flex justify-end gap-2">
          <button onClick={onCancel} className="h-9 px-4 text-[13px] font-medium text-text-primary bg-bg-tertiary hover:bg-bg-hover rounded-apple transition-colors">
            {cancelLabel}
          </button>
          <button ref={confirmRef} onClick={onConfirm} className={cn("h-9 px-4 text-[13px] font-medium rounded-apple transition-colors", variantStyles[variant])}>
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
