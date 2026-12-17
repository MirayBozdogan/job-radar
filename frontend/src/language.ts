import { createContext, useContext } from "react";
import { TEXTS, type Language } from "./texts";

export const LanguageContext = createContext<Language>("en");

export function useTexts() {
  return TEXTS[useContext(LanguageContext)];
}
