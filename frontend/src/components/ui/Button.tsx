import { cn } from "@/utils/cn";
import type { ButtonHTMLAttributes, ReactNode } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
  icon?: ReactNode;
  children?: ReactNode;
}

export function Button({ variant = "primary", size = "md", className, children, icon, ...props }: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center rounded-apple font-medium transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-accent/40 disabled:opacity-50 disabled:cursor-not-allowed select-none",
        variant === "primary" && "bg-accent text-white hover:bg-accent-hover active:scale-[0.98] shadow-sm",
        variant === "secondary" && "bg-bg-tertiary text-text-primary hover:bg-bg-hover active:bg-bg-active border border-transparent",
        variant === "ghost" && "text-text-secondary hover:text-text-primary hover:bg-bg-tertiary",
        variant === "danger" && "bg-red-50 text-red-600 hover:bg-red-100 border border-red-200",
        size === "sm" && "h-8 px-3 text-[13px] gap-1.5",
        size === "md" && "h-9 px-4 text-sm gap-1.5",
        size === "lg" && "h-11 px-5 text-[15px] gap-2",
        className
      )}
      {...props}
    >
      {icon}
      {children}
    </button>
  );
}
