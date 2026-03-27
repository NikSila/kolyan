import { useMemo } from "react";

interface TelegramUser {
  id: number;
  first_name: string;
  last_name?: string;
  username?: string;
  language_code?: string;
  is_premium?: boolean;
  photo_url?: string;
}

interface TelegramThemeParams {
  bg_color?: string;
  text_color?: string;
  hint_color?: string;
  link_color?: string;
  button_color?: string;
  button_text_color?: string;
  secondary_bg_color?: string;
}

interface TelegramWebApp {
  initData: string;
  initDataUnsafe: {
    user?: TelegramUser;
    [key: string]: unknown;
  };
  colorScheme: "light" | "dark";
  themeParams: TelegramThemeParams;
  ready: () => void;
  expand: () => void;
  close: () => void;
  [key: string]: unknown;
}

declare global {
  interface Window {
    Telegram?: {
      WebApp?: TelegramWebApp;
    };
  }
}

export function useTelegram() {
  return useMemo(() => {
    const webApp = window.Telegram?.WebApp ?? null;

    return {
      webApp,
      user: webApp?.initDataUnsafe?.user ?? null,
      initData: webApp?.initData ?? "",
      colorScheme: webApp?.colorScheme ?? "dark",
      themeParams: webApp?.themeParams ?? {},
    };
  }, []);
}
