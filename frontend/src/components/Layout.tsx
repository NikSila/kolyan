import type { ReactNode } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { useLanguage } from "../hooks/useLanguage";
import BalanceBadge from "./BalanceBadge";

const tabsRu = [
  { path: "/", icon: "🏠", label: "Главная" },
  { path: "/clips", icon: "🎞️", label: "Клипы" },
  { path: "/balance", icon: "💰", label: "Баланс" },
] as const;

const tabsEn = [
  { path: "/", icon: "🏠", label: "Home" },
  { path: "/clips", icon: "🎞️", label: "Clips" },
  { path: "/balance", icon: "💰", label: "Balance" },
] as const;

export default function Layout({ children }: { children: ReactNode }) {
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const { language, setLanguage, label } = useLanguage();
  const tabs = language === "ru" ? tabsRu : tabsEn;

  const isActive = (path: string) =>
    path === "/" ? pathname === "/" : pathname.startsWith(path);

  const toggleLang = () => setLanguage(language === "ru" ? "en" : "ru");

  return (
    <div className="flex h-dvh flex-col bg-[#0a0a0f] text-[#e0e0e0]">
      <header className="flex shrink-0 items-center justify-between border-b border-[#1e1e2e] px-4 py-3">
        <h1 className="text-lg font-bold tracking-wide text-white">
          {language === "ru" ? "КОЛЯН" : "KOLYAN"}
        </h1>
        <div className="flex items-center gap-2">
          <button
            onClick={toggleLang}
            className="rounded-full bg-[#1e1e2e] px-2.5 py-1 text-xs font-semibold text-[#a29bfe] transition-colors hover:bg-[#2a2a3a]"
            title={language === "ru" ? "Язык приложения и контента" : "App and AI content language"}
          >
            {label}
          </button>
          <BalanceBadge />
        </div>
      </header>

      <main className="flex-1 overflow-y-auto px-4 py-4 pb-20">{children}</main>

      <nav className="fixed inset-x-0 bottom-0 z-50 flex shrink-0 items-center justify-around border-t border-[#1e1e2e] bg-[#0a0a0f]/95 px-2 pb-[env(safe-area-inset-bottom)] pt-1 backdrop-blur-sm">
        {tabs.map((tab) => {
          const active = isActive(tab.path);
          return (
            <button
              key={tab.path}
              onClick={() => navigate(tab.path)}
              className={`flex flex-col items-center gap-0.5 rounded-lg px-3 py-1.5 text-xs transition-colors ${
                active
                  ? "text-[#6c5ce7]"
                  : "text-[#8a8a9a] hover:text-[#e0e0e0]"
              }`}
            >
              <span className="text-lg">{tab.icon}</span>
              <span className={active ? "font-semibold" : ""}>{tab.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
