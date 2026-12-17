import { useCallback, useEffect, useState } from "react";
import { firstLanguage, LanguageContext, saveLanguage } from "./language";
import { Panel } from "./Panel";
import { forgetSession, isSignedIn } from "./session";
import { SignIn } from "./SignIn";
import type { Language } from "./texts";

export function App() {
  const [language, setLanguage] = useState<Language>(firstLanguage);
  const [signedIn, setSignedIn] = useState(isSignedIn);

  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);

  const leave = useCallback(() => {
    forgetSession();
    setSignedIn(false);
  }, []);

  const changeLanguage = () => {
    const next = language === "en" ? "tr" : "en";
    saveLanguage(next);
    setLanguage(next);
    return next;
  };

  return (
    <LanguageContext value={language}>
      {signedIn ? (
        <Panel onLeave={leave} onChangeLanguage={changeLanguage} />
      ) : (
        <SignIn onDone={() => setSignedIn(true)} onChangeLanguage={changeLanguage} />
      )}
    </LanguageContext>
  );
}
