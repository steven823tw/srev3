import { httpClient } from "./client";
import type { Asset, AssetListParams, AssetListResponse } from "@/types/asset";
import { adaptAssetList, adaptAsset } from "./adapters";

export async function getAssets(params?: AssetListParams): Promise<AssetListResponse> {
  const raw = await httpClient.get<any>("/assets", params as Record<string, string | number | boolean | undefined>);
  return adaptAssetList(raw);
}

export async function getAssetById(id: string): Promise<Asset> {
  const raw = await httpClient.get<any>(`/assets/${id}`);
  return adaptAsset(raw);
}
