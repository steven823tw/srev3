import { httpClient } from "./client";
import type { Asset, AssetListParams, AssetListResponse } from "@/types/asset";

const USE_MOCK = true;

export async function getAssets(params?: AssetListParams): Promise<AssetListResponse> {
  if (USE_MOCK) {
    const { mockAssets } = await import("./mockData");
    let filtered = [...mockAssets];
    if (params?.type) filtered = filtered.filter((a) => a.type === params.type);
    if (params?.platform) filtered = filtered.filter((a) => a.platform === params.platform);
    if (params?.status) filtered = filtered.filter((a) => a.status === params.status);
    if (params?.search) {
      const q = params.search.toLowerCase();
      filtered = filtered.filter((a) => a.name.toLowerCase().includes(q) || a.ip.includes(q) || a.os.toLowerCase().includes(q));
    }
    if (params?.sort) {
      const order = params.order === "desc" ? -1 : 1;
      filtered.sort((a, b) => {
        const key = params.sort as keyof Asset;
        const aVal = a[key];
        const bVal = b[key];
        if (typeof aVal === "string" && typeof bVal === "string") return aVal.localeCompare(bVal) * order;
        return 0;
      });
    }
    const page = params?.page ?? 1;
    const pageSize = params?.pageSize ?? 20;
    const start = (page - 1) * pageSize;
    return { items: filtered.slice(start, start + pageSize), total: filtered.length, page, pageSize };
  }
  return httpClient.get<AssetListResponse>("/assets", params as Record<string, string | number | boolean | undefined>);
}

export async function getAssetById(id: string): Promise<Asset> {
  if (USE_MOCK) {
    const { mockAssets } = await import("./mockData");
    const asset = mockAssets.find((a) => a.id === id);
    if (!asset) throw new Error("Asset not found");
    return asset;
  }
  return httpClient.get<Asset>(`/assets/${id}`);
}
