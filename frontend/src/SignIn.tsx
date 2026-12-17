import { useState } from "react";
import { codeOf } from "./failure";
import { Icon } from "./Icon";
import { useTexts } from "./language";
import { Logo } from "./Logo";
import * as session from "./session";
import { ThemePicker } from "./ThemePicker";

type Step = "signIn" | "signUp" | "confirm" | "forgot" | "reset";

export function SignIn({ onDone, onChangeLanguage }: { onDone: () => void; onChangeLanguage: () => void }) {
  const t = useTexts();
  const [step, setStep] = useState<Step>("signIn");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState<string>();
  const [busy, setBusy] = useState(false);

  const go = (next: Step) => {
    setStep(next);
    setError(undefined);
    setCode("");
    if (next === "forgot" || next === "reset") setPassword("");
  };

  const run = async (action: () => Promise<unknown>) => {
    setBusy(true);
    setError(undefined);
    try {
      await action();
    } catch (failure) {
      setError(codeOf(failure));
    } finally {
      setBusy(false);
    }
  };

  const enter = async () => {
    await session.signIn(email, password);
    onDone();
  };

  const submit: Record<Step, () => Promise<unknown>> = {
    signIn: () =>
      enter().catch(async (failure) => {
        if (codeOf(failure) !== "UserNotConfirmedException") throw failure;
        await session.resendCode(email);
        go("confirm");
      }),
    signUp: async () => {
      await session.signUp(email, password);
      go("confirm");
    },
    confirm: async () => {
      await session.confirmSignUp(email, code.trim());
      await enter();
    },
    forgot: async () => {
      await session.forgotPassword(email);
      go("reset");
    },
    reset: async () => {
      await session.resetPassword(email, code.trim(), password);
      await enter();
    },
  };

  const labels: Record<Step, string> = {
    signIn: t.signIn,
    signUp: t.signUp,
    confirm: t.confirm,
    forgot: t.sendCode,
    reset: t.savePassword,
  };

  const asksCode = step === "confirm" || step === "reset";
  const asksNewPassword = step === "signUp" || step === "reset";

  return (
    <div className="access">
      <section className="hero">
        <div className="brand">
          <Logo size={40} />
          <strong>Job Radar</strong>
        </div>
        <h2>{t.heroTitle}</h2>
        <p>{t.tagline}</p>
        <ul>
          {t.heroPoints.map((point) => (
            <li key={point}>
              <Icon name="check" />
              {point}
            </li>
          ))}
        </ul>
      </section>
      <main>
        <header>
          <h1>{labels[step]}</h1>
          <ThemePicker />
          <button type="button" className="ghost" onClick={onChangeLanguage}>
            <Icon name="globe" />
            {t.otherLanguage}
          </button>
        </header>
        {asksCode && <p className="muted">{t.codeSent(email)}</p>}

        <form
          onSubmit={(event) => {
            event.preventDefault();
            void run(submit[step]);
          }}
        >
          {!asksCode && (
            <label>
              {t.email}
              <input
                type="email"
                autoComplete="username"
                value={email}
                onChange={(event) => setEmail(event.target.value.trim())}
                required
              />
            </label>
          )}
          {asksCode && (
            <label>
              {t.code}
              <input
                inputMode="numeric"
                autoComplete="one-time-code"
                value={code}
                onChange={(event) => setCode(event.target.value)}
                required
              />
            </label>
          )}
          {(step === "signIn" || asksNewPassword) && (
            <label>
              {step === "reset" ? t.newPassword : t.password}
              <input
                type="password"
                autoComplete={asksNewPassword ? "new-password" : "current-password"}
                minLength={asksNewPassword ? 10 : undefined}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                required
              />
              {asksNewPassword && <span className="muted small">{t.passwordHint}</span>}
            </label>
          )}
          {error && (
            <p className="failed" role="alert">
              {t.errors[error] ?? t.errors.unknown}
            </p>
          )}
          <button className="primary" disabled={busy}>
            {busy ? t.working : labels[step]}
          </button>
        </form>

        {step === "signUp" && <p className="muted small">{t.privacy}</p>}

        <nav>
          {step === "signIn" && <button onClick={() => go("signUp")}>{t.signUp}</button>}
          {step === "signIn" && <button onClick={() => go("forgot")}>{t.forgot}</button>}
          {step === "confirm" && (
            <button disabled={busy} onClick={() => void run(() => session.resendCode(email))}>
              {t.sendAgain}
            </button>
          )}
          {step !== "signIn" && <button onClick={() => go("signIn")}>{t.haveAccount}</button>}
        </nav>
      </main>
    </div>
  );
}
