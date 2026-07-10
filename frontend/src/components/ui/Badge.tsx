import { cn } from "@/utils/cn";
import type { ReactNode } from "react";

interface BadgeProps {
  children: ReactNode;
  variant?: "default" | "outline" | "solid" | "green" | "red" | "blue" | "yellow" | "gray" | "orange" | "cyan";
  className?: string;
}

const COLOR_MAP: Record<string, string> = {
  green: "bg-green-100 text-green-700",
  red: "bg-red-100 text-red-700",
  blue: "bg-blue-100 text-blue-700",
  yellow: "bg-yellow-100 text-yellow-700",
  gray: "bg-gray-100 text-gray-600",
  orange: "bg-orange-100 text-orange-700",
  cyan: "bg-cyan-100 text-cyan-700",
};

export function Badge({ children, variant = "default", className }: BadgeProps) {
  const colorClass = COLOR_MAP[variant];
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium tracking-tight",
        variant === "outline" && "border border-gray-300 bg-white text-gray-700",
        colorClass ?? (!colorClass && variant !== "outline" ? "bg-gray-100 text-gray-600" : ""),
        className
      )}
    >
      {children}
    </span>
  );
}
