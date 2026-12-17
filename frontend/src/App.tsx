import { useCallback, useState } from "react";
import { Panel } from "./Panel";
import { forgetSession, isSignedIn } from "./session";
import { SignIn } from "./SignIn";

export function App() {
  const [signedIn, setSignedIn] = useState(isSignedIn);

  const leave = useCallback(() => {
    forgetSession();
    setSignedIn(false);
  }, []);

  return signedIn ? <Panel onLeave={leave} /> : <SignIn onDone={() => setSignedIn(true)} />;
}
