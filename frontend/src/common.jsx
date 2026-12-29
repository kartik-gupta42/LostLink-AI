import React, { useState, useEffect, useRef } from "react";
import { ThemeButton } from "./Overview";
import { Link2, ArrowRight } from "lucide-react";
import { api, message } from "./api";
import { useParams } from "react-router-dom";

export function MatchDecision({ result }) {
  const labels = {
    strong: "Strong candidate · Eligible for automatic alert",
    uncertain: "Possible match · Manual review only",
    incompatible: "Incompatible · No automatic alert",
  };
  if (!labels[result.decision]) return null;
  return (
    <div className="stack">
      <strong>{labels[result.decision]}</strong>
      <p>{result.decision_reason}</p>
    </div>
  );
}

export function Brand() {
  return (
    <div className="brand">
      <i>
        <Link2 size={28} />
      </i>
      LostLink <small>AI</small>
    </div>
  );
}
export function Submit({ action, children, className = "" }) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <form
      aria-busy={busy}
      className={"stack " + className}
      onSubmit={async (e) => {
        e.preventDefault();
        const form = e.currentTarget;
        if (busy) return;
        setBusy(true);
        setError("");
        try {
          await action(
            Object.fromEntries(new FormData(form)),
            form,
            e.nativeEvent.submitter?.value,
          );
        } catch (e) {
          setError(message(e));
        } finally {
          setBusy(false);
        }
      }}
    >
      {children}
      {error && <p role="alert">{error}</p>}
      {busy && <p role="status">Working…</p>}
    </form>
  );
}
export function MailCode({ purpose, member = false }) {
  const [status, set] = useState("");
  const [busy, wait] = useState(false);
  return <>
    <button type="button" className="soft" disabled={busy} onClick={async e=>{
      const email=e.currentTarget.form.elements.email;
      if (!member && !email.reportValidity()) return;
      wait(true);
      try {
        if(member) await api.post("/me/code", null, {params:{purpose}});
        else await api.post("/auth/code",{purpose,email:email.value});
        set("Check your inbox. Codes expire in 10 minutes. Wait one minute before resending.");
      } catch(err) {set(message(err));} finally {wait(false);}
    }}>Request email code</button>
    <p role="status">{status}</p>
    <label>Eight-digit email code<input name="code" inputMode="numeric" autoComplete="one-time-code" required pattern="[0-9]{8}" /></label>
  </>;
}

export function Entry({ onAuth }) {
  const [reset, resetMode] = useState(false);
  const [required, requireCode] = useState(false);
  const [feedback, feedbackText] = useState("");
  useEffect(()=>{ if(!token) api.get("/auth/options").then(r=>requireCode(r.data.required)).catch(()=>feedbackText("Account settings unavailable. Try refreshing.")); },[]);

  const { token } = useParams();
  const [newUser, toggle] = useState(false),
    [done, set] = useState(false);
  return (
    <main className="entry">
      <section>
        <div className="row">
          <Brand />
          <ThemeButton />
        </div>
        <div>
          <span className="eyebrow">Lost &amp; found network</span>
          <h1>
            Find what
            <br />
            belongs to <em>you.</em>
          </h1>
          <p>
            Report a missing item, compare possible matches and arrange a
            verified pickup with your organization.
          </p>
        </div>
        <img src="/campus.svg" alt="" />
      </section>
      <article>
        <div className="stack">
          {token ? (
            <>
              <h2>{done ? "Owner notified" : "Found a tagged item?"}</h2>
              <p>
                Leave it at a staffed campus desk. Keep personal details
                private.
              </p>
              {!done && (
                <Submit
                  action={async (d) => {
                    await api.post("/return/" + token, d);
                    set(true);
                  }}
                >
                  <label>
                    Where did you leave it?
                    <input
                      name="location"
                      placeholder="Library reception"
                      required
                      minLength={3}
                      maxLength={150}
                    />
                  </label>
                  <button>Notify owner</button>
                </Submit>
              )}
              <a href="/">Open LostLink</a>
            </>
          ) : (
            <>
              {feedback && <p role="status">{feedback}</p>}
              <h2>{reset ? "Reset your password" : newUser ? "Create your account" : "Welcome back"}</h2>
              <p>
                {reset ? "Use the email linked to your account. If email is unavailable, contact a local operator." : newUser
                  ? "Use your email to get started."
                  : "Sign in to your LostLink account."}
              </p>
              <Submit
                key={String(newUser)+String(reset)}
                action={async (d) => {
                  if(reset){
                    await api.post("/auth/reset",d);
                    resetMode(false);feedbackText("If an account exists, sign in with the new password.");
                  } else onAuth((await api.post(newUser ? "/register" : "/login", d)).data);
                }}
              >
                {newUser && (
                  <label>
                    Full name
                    <input
                      name="name"
                      required
                      minLength={2}
                      maxLength={60}
                      autoComplete="name"
                    />
                  </label>
                )}
                <label>
                  Email address
                  <input
                    type="email"
                    name="email"
                    placeholder="you@example.org"
                    required
                    autoComplete="email"
                  />
                </label>
                <label>
                  {reset ? "New password" : "Password"}
                  <input
                    type="password"
                    name="password"
                    minLength={10}
                    maxLength={128}
                    required
                    placeholder="At least 10 characters"
                    autoComplete={reset || newUser ? "new-password" : "current-password"}
                  />
                </label>
                {(reset || (newUser && required)) && <MailCode purpose={reset ? "password reset" : "registration"} />}
                <button>
                  {reset ? "Reset password" : newUser ? "Create account" : "Sign in"}{" "}
                  <ArrowRight size={17} />
                </button>
              </Submit>
              <a href="/public">Browse public listings</a>
              {!newUser && <button className="plain" onClick={()=>resetMode(!reset)}>{reset?"Back to sign in":"Forgot password?"}</button>}
              <button className="plain" onClick={() => {resetMode(false);toggle(!newUser);}}>
                {newUser
                  ? "Already registered? Sign in"
                  : "New to LostLink? Create account"}
              </button>
            </>
          )}
        </div>
      </article>
    </main>
  );
}
export function Modal({ title, close, children }) {
  const ref = useRef();
  useEffect(() => {
    const opener = document.activeElement;
    const dialog = ref.current;
    dialog.showModal();
    return () => {
      dialog.close();
      if (opener?.isConnected) opener.focus();
    };
  }, []);
  return (
    <dialog aria-label={title} ref={ref} onCancel={close}>
      <div className="row mb-5">
        <h2>{title}</h2>
        <button aria-label="Close" className="soft" onClick={close}>
          ×
        </button>
      </div>
      {children}
    </dialog>
  );
}
