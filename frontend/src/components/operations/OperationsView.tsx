import { useState, useCallback } from "react";
import { useOperations } from "@/hooks/useOperations";
import { Tabs } from "@/components/ui/Tabs";
import { EmptyState } from "@/components/ui/EmptyState";
import { SkeletonCard } from "@/components/ui/Skeleton";
import { OperationCard } from "./OperationCard";
import { OperationDetail } from "./OperationDetail";
import { Terminal } from "lucide-react";
import { OPERATION_STATUSES } from "@/utils/constants";
import type { Operation } from "@/types/operation";
import type { OperationStatus } from "@/utils/constants";

const statusTabs = [
  { id: "all", label: "All" },
  ...OPERATION_STATUSES.map((s) => ({ id: s, label: s.charAt(0).toUpperCase() + s.slice(1) })),
];

/** Operations page with status tabs and operation cards */
export function OperationsView() {
  const [activeStatus, setActiveStatus] = useState("all");
  const [detailOp, setDetailOp] = useState<Operation | null>(null);

  const { data, isLoading } = useOperations({
    status: activeStatus !== "all" ? (activeStatus as OperationStatus) : undefined,
  });

  const operations = data?.items ?? [];

  const handleViewDetail = useCallback((op: Operation) => {
    setDetailOp(op);
  }, []);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-text-primary">Operations</h1>
      </div>

      {/* Status tabs */}
      <Tabs tabs={statusTabs} activeTab={activeStatus} onTabChange={setActiveStatus} />

      {/* Operation list */}
      {isLoading ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }, (_, i) => (
            <SkeletonCard key={i} />
          ))}
        </div>
      ) : operations.length > 0 ? (
        <div className="space-y-3">
          {operations.map((op) => (
            <OperationCard
              key={op.id}
              operation={op}
              onViewDetail={handleViewDetail}
            />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={Terminal}
          title="No operations found"
          description="No operations match the current filter."
        />
      )}

      {/* Detail modal */}
      <OperationDetail
        operation={detailOp}
        isOpen={detailOp !== null}
        onClose={() => setDetailOp(null)}
      />
    </div>
  );
}
