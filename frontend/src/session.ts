import { Failure, send } from "./failure";

/** Signs users in with Amazon Cognito. Passwords go to Cognito only, never to our API. */

type Session = { idToken: string; accessToken: string; refreshToken: string; expiresAt: number };
type Tokens = { IdToken: string; AccessToken: string; RefreshToken?: string; ExpiresIn: number };

const KEY = "job-radar-session";
let config: Promise<{ cognito: string; clientId: string }> | undefined;
let refreshing: Promise<Session> | undefined;

async function loadConfig() {
  const response = await send("/config.json", {});
  if (!response.ok) throw new Failure("unknown");
  return response.json();
}

async function cognito(action: string, body: object) {
  config ??= loadConfig();
  const { cognito, clientId } = await config.catch((error) => {
    config = undefined;
    throw error;
  });
  const response = await send(cognito, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-amz-json-1.1",
      "X-Amz-Target": `AWSCognitoIdentityProviderService.${action}`,
    },
    body: JSON.stringify(action === "DeleteUser" ? body : { ClientId: clientId, ...body }),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Failure(String(data.__type ?? "unknown").split("#").at(-1)!);
  return data;
}

function read(): Session | undefined {
  const text = localStorage.getItem(KEY);
  return text ? JSON.parse(text) : undefined;
}

function keep(tokens: Tokens, refreshToken: string): Session {
  const session = {
    idToken: tokens.IdToken,
    accessToken: tokens.AccessToken,
    refreshToken: tokens.RefreshToken ?? refreshToken,
    expiresAt: Date.now() + tokens.ExpiresIn * 1000,
  };
  localStorage.setItem(KEY, JSON.stringify(session));
  return session;
}

export const isSignedIn = () => read() !== undefined;
export const forgetSession = () => localStorage.removeItem(KEY);

/** Returns a session that is valid for at least another minute. */
async function freshSession() {
  const session = read();
  if (!session) throw new Failure("signed_out");
  if (session.expiresAt > Date.now() + 60_000) return session;

  refreshing ??= cognito("InitiateAuth", {
    AuthFlow: "REFRESH_TOKEN_AUTH",
    AuthParameters: { REFRESH_TOKEN: session.refreshToken },
  })
    .then((data) => keep(data.AuthenticationResult, session.refreshToken))
    .catch((error) => {
      throw error instanceof Failure && error.code === "NotAuthorizedException" ? new Failure("signed_out") : error;
    })
    .finally(() => (refreshing = undefined));
  return refreshing;
}

export const idToken = async () => (await freshSession()).idToken;

export async function signIn(email: string, password: string) {
  const data = await cognito("InitiateAuth", {
    AuthFlow: "USER_PASSWORD_AUTH",
    AuthParameters: { USERNAME: email, PASSWORD: password },
  });
  keep(data.AuthenticationResult, "");
}

export const signUp = (email: string, password: string) =>
  cognito("SignUp", { Username: email, Password: password, UserAttributes: [{ Name: "email", Value: email }] });
export const confirmSignUp = (email: string, code: string) =>
  cognito("ConfirmSignUp", { Username: email, ConfirmationCode: code });
export const resendCode = (email: string) => cognito("ResendConfirmationCode", { Username: email });
export const forgotPassword = (email: string) => cognito("ForgotPassword", { Username: email });
export const resetPassword = (email: string, code: string, password: string) =>
  cognito("ConfirmForgotPassword", { Username: email, ConfirmationCode: code, Password: password });

export async function signOut() {
  const session = read();
  forgetSession();
  // The user is signed out here in any case. Cognito then also forgets the session.
  if (session) await cognito("RevokeToken", { Token: session.refreshToken }).catch(() => undefined);
}

export async function deleteUser() {
  await cognito("DeleteUser", { AccessToken: (await freshSession()).accessToken });
  forgetSession();
}
