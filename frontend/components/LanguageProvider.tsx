"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";

type Language = "zh" | "en";
type LanguageContextValue = {
  language: Language;
  toggleLanguage: () => void;
};

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [language, setLanguage] = useState<Language>("zh");

  useEffect(() => {
    const saved = window.localStorage.getItem("grantmind-language");
    if (saved === "zh" || saved === "en") setLanguage(saved);
  }, []);

  const value = useMemo(
    () => ({
      language,
      toggleLanguage: () => {
        const next = language === "zh" ? "en" : "zh";
        setLanguage(next);
        window.localStorage.setItem("grantmind-language", next);
      },
    }),
    [language],
  );

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLanguage() {
  const context = useContext(LanguageContext);
  if (!context) throw new Error("useLanguage must be used inside LanguageProvider");
  return context;
}
