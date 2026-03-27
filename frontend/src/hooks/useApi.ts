import { useCallback } from "react";
import { useTelegram } from "./useTelegram";

const BASE_URL = import.meta.env.VITE_API_URL ?? "";

export function useApi() {
  const { initData } = useTelegram();

  const apiFetch = useCallback(
    async <T = unknown>(path: string, options?: RequestInit): Promise<T> => {
      const headers = new Headers(options?.headers);
      if (initData) {
        headers.set("X-Telegram-Init-Data", initData);
      }
      if (!headers.has("Content-Type") && !(options?.body instanceof FormData)) {
        headers.set("Content-Type", "application/json");
      }

      const response = await fetch(`${BASE_URL}${path}`, {
        ...options,
        headers,
      });

      if (!response.ok) {
        const errorBody = await response.text().catch(() => "");
        throw new Error(
          `API error ${response.status}: ${errorBody || response.statusText}`,
        );
      }

      return response.json() as Promise<T>;
    },
    [initData],
  );

  return { apiFetch };
}
