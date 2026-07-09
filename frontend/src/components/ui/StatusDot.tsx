import { cn } from "@/utils/cn";

interface StatusDotProps {
  status: "online" | "offline" | "warning" | "error" | "running" | "pending" | "completed" | "failed" | "cancelled" | "active" | "acknowledged" | "resolved";
  size?: "sm" | "md" | "lg";
  className?: string;
}

const statusColors: Record<string, string> = {
  online: "bg-emerald-500",
  completed: "bg-emerald-500",
  resolved: "bg-emerald-500",
  active: "bg-red-500",
  offline: "bg-gray-400",
  cancelled: "bg-gray-400",
  warning: "bg-amber-500",
  pending: "bg-amber-500",
  error: "bg-red-500",
  failed: "bg-red-500",
  running: "bg-violet-500",
  acknowledged: "bg-violet-500",
};

export function StatusDot({ status, size = "md", className }: StatusDotProps) {
  return (
    <span
      className={cn(
        "inline-block rounded-full",
        size === "sm" && "h-1.5 w-1.5",
        size === "md" && "h-2 w-2",
        size === "lg" && "h-2.5 w-2.5",
        statusColors[status] ?? "bg-gray-400",
        (status === "running" || status === "pending" || status === "active") && "animate-pulse",
        className
      )}
      aria-label={`状态: ${status}`}
    />
  );
}
