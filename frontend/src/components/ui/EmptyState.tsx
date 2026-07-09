import { cn } from "@/utils/cn";
import type { LucideIcon } from "lucide-react";
import { Button } from "./Button";

interface EmptyStateProps {
  icon: LucideIcon;
  title: string;
  description: string;
  action?: { label: string; onClick: () => void };
  className?: string;
}

export function EmptyState({ icon: Icon, title, description, action, className }: EmptyStateProps) {
  return (
    <div className={cn("flex flex-col items-center justify-center py-16 text-center", className)}>
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-appleLg bg-bg-tertiary">
        <Icon className="h-7 w-7 text-text-tertiary" />
      </div>
      <h3 className="text-[15px] font-semibold text-text-primary mb-1">{title}</h3>
      <p className="text-[13px] text-text-secondary mb-5 max-w-md leading-relaxed">{description}</p>
      {action && <Button variant="secondary" onClick={action.onClick}>{action.label}</Button>}
    </div>
  );
}
