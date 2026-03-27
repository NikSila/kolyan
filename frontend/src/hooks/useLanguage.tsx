import { createContext, useContext, useState, type ReactNode } from "react";

type Lang = "ru" | "en";

interface LanguageCtx {
  language: Lang;
  setLanguage: (l: Lang) => void;
  label: string;
}

const Ctx = createContext<LanguageCtx>({
  language: "ru",
  setLanguage: () => {},
  label: "RU",
});

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [language, setLanguage] = useState<Lang>("ru");
  const label = language === "ru" ? "RU" : "EN";
  return (
    <Ctx.Provider value={{ language, setLanguage, label }}>
      {children}
    </Ctx.Provider>
  );
}

export function useLanguage() {
  return useContext(Ctx);
}
