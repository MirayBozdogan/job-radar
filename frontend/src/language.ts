import { createContext, useContext } from "react";
import { TEXTS, type Language } from "./texts";

const KEY = "job-radar-language";

export const LanguageContext = createContext<Language>("en");

export function useTexts() {
  return TEXTS[useContext(LanguageContext)];
}

export function firstLanguage(): Language {
  const saved = localStorage.getItem(KEY);
  if (saved === "en" || saved === "tr") return saved;
  return navigator.language.startsWith("tr") ? "tr" : "en";
}

export function saveLanguage(language: Language) {
  localStorage.setItem(KEY, language);
}
