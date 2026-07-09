import { cn } from "@/utils/cn";

interface SkeletonProps { className?: string; count?: number; }
export function Skeleton({ className, count = 1 }: SkeletonProps) {
  return (
    <>
      {Array.from({ length: count }, (_, i) => (
        <div key={i} className={cn("animate-pulse rounded-md bg-bg-tertiary", className)} aria-hidden="true" />
      ))}
    </>
  );
}

export function SkeletonCard({ className }: { className?: string }) {
  return (
    <div className={cn("rounded-appleLg border border-border bg-bg-secondary p-5 space-y-3", className)} role="status">
      <Skeleton className="h-4 w-3/4" />
      <Skeleton className="h-3 w-full" />
      <Skeleton className="h-3 w-2/3" />
    </div>
  );
}

export function SkeletonTable({ rows = 5, cols = 4, className }: { rows?: number; cols?: number; className?: string }) {
  return (
    <div className={cn("space-y-2", className)} role="status">
      <div className="flex gap-4 px-1 py-2">
        {Array.from({ length: cols }, (_, j) => (
          <Skeleton key={`h-${j}`} className={cn("h-4", j === 0 ? "w-1/4" : "flex-1")} />
        ))}
      </div>
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="flex gap-4 rounded-md px-1 py-2">
          {Array.from({ length: cols }, (_, j) => (
            <Skeleton key={j} className={cn("h-6", j === 0 ? "w-1/4" : "flex-1")} />
          ))}
        </div>
      ))}
    </div>
  );
}
