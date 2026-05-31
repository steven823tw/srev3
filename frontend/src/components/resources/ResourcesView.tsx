import { useState, useCallback } from "react";

import { useAssets } from "@/hooks/useAssets";
import { useFilterStore } from "@/stores/filterStore";
import { Tabs } from "@/components/ui/Tabs";
import { EmptyState } from "@/components/ui/EmptyState";
import { FilterBar } from "./FilterBar";
import { AssetTable } from "./AssetTable";
import { DetailPanel } from "./DetailPanel";
import { BatchActions } from "./BatchActions";
import { Server } from "lucide-react";
import type { Asset } from "@/types/asset";
import type { AssetType } from "@/utils/constants";

const TYPE_TABS = [
  { id: "vm", label: "Virtual Machines" },
  { id: "physical", label: "Physical Hosts" },
  { id: "storage", label: "Storage" },
];

/** Resources page with asset list, filters, and detail panel */
export function ResourcesView() {
  const { assetType, assetPlatform, assetStatus, assetSearch, setAssetType } = useFilterStore();
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());

  const { data, isLoading } = useAssets({
    type: assetType || undefined,
    platform: assetPlatform || undefined,
    status: assetStatus || undefined,
    search: assetSearch || undefined,
  });

  const assets = data?.items ?? [];

  const handleSelect = useCallback((id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }, []);

  const handleSelectAll = useCallback((ids: string[]) => {
    setSelectedIds(new Set(ids));
  }, []);

  const handleRowClick = useCallback((asset: Asset) => {
    setSelectedAsset(asset);
  }, []);

  const handleClearSelection = useCallback(() => {
    setSelectedIds(new Set());
  }, []);

  return (
    <div className="flex h-full flex-col gap-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-text-primary">Resources</h1>
      </div>

      {/* Type tabs */}
      <Tabs
        tabs={TYPE_TABS}
        activeTab={assetType || "vm"}
        onTabChange={(id) => setAssetType(id as AssetType)}
      />

      {/* Filter bar */}
      <FilterBar />

      {/* Batch actions */}
      <BatchActions
        selectedCount={selectedIds.size}
        onClearSelection={handleClearSelection}
        onMigrate={() => {}}
        onShutdown={() => {}}
        onBoot={() => {}}
        onDelete={() => {}}
      />

      {/* Asset table */}
      {assets.length > 0 || isLoading ? (
        <AssetTable
          assets={assets}
          isLoading={isLoading}
          selectedIds={selectedIds}
          onSelect={handleSelect}
          onSelectAll={handleSelectAll}
          onRowClick={handleRowClick}
        />
      ) : (
        <EmptyState
          icon={Server}
          title="No resources found"
          description="No assets match your current filters. Try adjusting your search criteria."
        />
      )}

      {/* Detail panel */}
      <DetailPanel
        asset={selectedAsset}
        isLoading={false}
        onClose={() => setSelectedAsset(null)}
      />
    </div>
  );
}
