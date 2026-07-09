import { cn } from "@/utils/cn";
import type { ReactNode } from "react";
import type { Severity } from "@/utils/constants";
import { SEVERITY_CONFIG } from "@/utils/constants";

interface BadgeProps {
  children: ReactNode;
  severity?: Severity;
  variant?: "default" | "outline" | "solid";
  className?: string;
}

export function Badge({ children, severity, variant = "default", className }: BadgeProps) {
  const config = severity ? SEVERITY_CONFIG[severity] : null;
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium tracking-tight",
        variant === "outline" && "border bg-white",
        config
          ? cn(
              variant === "solid" ? cn(config.text.replace("text-", "bg-"), "text-white") : cn(config.bg, config.text),
              variant === "outline" && config.border
            )
          : "bg-bg-tertiary text-text-secondary",
        severity === "P0" && "animate-pulse-alert",
        className
      )}
    >
      {children}
    </span>
  );
}
