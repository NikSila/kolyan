const BASE_URL = import.meta.env.VITE_API_URL ?? "";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function getInitData(): string {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return (window as any).Telegram?.WebApp?.initData ?? "";
}

async function apiFetch<T = unknown>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const headers = new Headers(options?.headers);
  const initData = getInitData();
  if (initData) {
    headers.set("X-Telegram-Init-Data", initData);
  }
  if (!headers.has("Content-Type") && !(options?.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${BASE_URL}${path}`, { ...options, headers });

  if (!response.ok) {
    const errorBody = await response.text().catch(() => "");
    let msg = errorBody || response.statusText;
    try {
      const parsed = JSON.parse(errorBody);
      if (typeof parsed?.detail === "string") msg = parsed.detail;
    } catch {
      // keep raw text
    }
    throw new ApiError(response.status, msg);
  }

  // Some endpoints (e.g. DELETE) return 204 with an empty body.
  const raw = await response.text();
  if (!raw) return undefined as unknown as T;
  return JSON.parse(raw) as T;
}

// Users
export const getMe = () => apiFetch<{ tg_id: number; username: string | null; first_name: string | null; balance: number }>("/api/users/me");

// Characters
export interface CharacterData { id: number; name: string; description: string; style_keywords: string; image_url: string | null; is_default: boolean; created_at: string; }
export const getCharacters = () => apiFetch<CharacterData[]>("/api/characters/");
export const createCharacter = (data: { name: string; description?: string; style_keywords?: string }) =>
  apiFetch<CharacterData>("/api/characters/", { method: "POST", body: JSON.stringify(data) });
export const uploadCharacterImage = (id: number, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<CharacterData>(`/api/characters/${id}/image`, { method: "POST", body: form });
};
export const describeCharacter = (id: number) =>
  apiFetch<CharacterData>(`/api/characters/${id}/describe`, { method: "POST" });
export const updateCharacter = (id: number, data: { name?: string; description?: string; style_keywords?: string }) =>
  apiFetch<CharacterData>(`/api/characters/${id}`, { method: "PATCH", body: JSON.stringify(data) });
export const generateCharacterImageFromDescription = (id: number) =>
  apiFetch<CharacterData>(`/api/characters/${id}/image-from-description`, { method: "POST" });
export const deleteCharacter = (id: number) =>
  apiFetch(`/api/characters/${id}`, { method: "DELETE" });

// Scripts
export interface SceneData { description: string; characters: string[]; duration: string; }
export interface ScriptData { id: number; title: string; music_prompt: string; lyrics: string; scenes: SceneData[]; style: string; language: string; created_at: string; }
export const generateScript = (data: { prompt: string; style?: string; language?: string; character_ids?: number[]; scene_count?: number }) =>
  apiFetch<ScriptData>("/api/scripts/generate", { method: "POST", body: JSON.stringify(data) });
export const getScripts = () => apiFetch<ScriptData[]>("/api/scripts/");
export const getScript = (id: number) => apiFetch<ScriptData>(`/api/scripts/${id}`);
export const updateScript = (
  id: number,
  data: Partial<{
    title: string;
    music_prompt: string;
    lyrics: string;
    style: string;
    language: string;
    scenes: SceneData[];
  }>,
) => apiFetch<ScriptData>(`/api/scripts/${id}`, { method: "PATCH", body: JSON.stringify(data) });
export const deleteScript = (id: number) =>
  apiFetch(`/api/scripts/${id}`, { method: "DELETE" });

// Music
export interface AssetData { id: number; type: string; title: string; file_url: string; script_id: number | null; created_at: string; }
export interface VideoJobData {
  id: number;
  script_id: number;
  status: "queued" | "running" | "done" | "failed";
  total_scenes: number;
  completed_scenes: number;
  asset_ids: number[];
  error_message: string | null;
  created_at: string;
  updated_at: string;
}
export const generateMusic = (data: { script_id?: number; music_prompt?: string; lyrics?: string }) =>
  apiFetch<AssetData>("/api/music/generate", { method: "POST", body: JSON.stringify(data) });
export const uploadMusic = (file: File) => {
  const form = new FormData();
  form.append("file", file);
  return apiFetch<AssetData>("/api/music/upload", { method: "POST", body: form });
};
export const getMusic = () => apiFetch<AssetData[]>("/api/music/");
export const deleteMusicAsset = (id: number) =>
  apiFetch(`/api/music/${id}`, { method: "DELETE" });

// Videos
export const generateVideo = (data: { script_id?: number; prompt?: string; character_ids?: number[] }) =>
  apiFetch<AssetData>("/api/videos/generate", { method: "POST", body: JSON.stringify(data) });
export const generateVideosFromScript = (data: {
  script_id: number;
  character_ids?: number[];
  scene_indices?: number[];
  scene_count?: number;
}) =>
  apiFetch<AssetData[]>("/api/videos/generate-from-script", {
    method: "POST",
    body: JSON.stringify(data),
  });
export const generateVideosFromScriptAsync = (data: {
  script_id: number;
  character_ids?: number[];
  scene_indices?: number[];
  scene_count?: number;
}) =>
  apiFetch<VideoJobData>("/api/videos/generate-from-script/async", {
    method: "POST",
    body: JSON.stringify(data),
  });
export const getVideoJob = (jobId: number) =>
  apiFetch<VideoJobData>(`/api/videos/jobs/${jobId}`);
export const getVideos = () => apiFetch<AssetData[]>("/api/videos/");
export const deleteVideoAsset = (id: number) =>
  apiFetch(`/api/videos/${id}`, { method: "DELETE" });

// Clips
export const assembleClip = (data: { video_ids: number[]; music_id?: number | null }) =>
  apiFetch<AssetData>("/api/clips/assemble", { method: "POST", body: JSON.stringify(data) });
export const getClips = () => apiFetch<AssetData[]>("/api/clips/");
export const deleteClipAsset = (id: number) =>
  apiFetch(`/api/clips/${id}`, { method: "DELETE" });

// Payments
export interface PaymentData { id: number; amount: number; status: string; created_at: string; }
export interface BalanceData { balance: number; payments: PaymentData[]; }
export interface TopUpResult { payment_id: number; amount: number; payment_url: string; status: string; }
export const getBalance = () => apiFetch<BalanceData>("/api/payments/balance");
export const topUp = (data: { amount: number }) =>
  apiFetch<TopUpResult>("/api/payments/topup", { method: "POST", body: JSON.stringify(data) });
