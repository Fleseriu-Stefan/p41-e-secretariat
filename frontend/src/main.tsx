import { useEffect, useRef, useState, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import { Portal } from "./Portal";
import "./styles.css";
import "./portal.css";

const roleLabels = {
  student: "Student",
  secretary: "Secretariat",
  approver: "Decan",
  admin: "Administrator",
};
type Role = keyof typeof roleLabels;
type LoginField = "email" | "password";

const serviceError = "Serviciul de autentificare nu este disponibil momentan. Încearcă din nou mai târziu.";

async function readRole(response: Response): Promise<Role> {
  const body: unknown = await response.json();
  if (typeof body === "object" && body !== null && "role" in body
      && typeof body.role === "string" && Object.hasOwn(roleLabels, body.role)) {
    return body.role as Role;
  }
  throw new Error("Invalid role response");
}

function loginError(response: Response): string {
  switch (response.status) {
    case 401:
      return "Adresa de e-mail sau parola este incorectă. Verifică datele și încearcă din nou.";
    case 403:
      return "Nu te poți autentifica din această pagină. Reîncarcă pagina și încearcă din nou.";
    case 422:
      return "Verifică adresa de e-mail și parola.";
    case 429: {
      const seconds = Number(response.headers.get("Retry-After"));
      if (Number.isSafeInteger(seconds) && seconds > 0) {
        const delay = new Intl.RelativeTimeFormat("ro").format(seconds, "second");
        return `Ai încercat de prea multe ori. Încearcă din nou ${delay}.`;
      }
      return "Ai încercat de prea multe ori. Încearcă din nou mai târziu.";
    }
    default:
      return serviceError;
  }
}

function LoginPage() {
  const [role, setRole] = useState<Role | null>(null);
  const [operation, setOperation] = useState<"restore" | "login" | "change" | "logout" | null>("restore");
  const [temporary, setTemporary] = useState<{ email: string; password: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<LoginField, string>>>({});
  const emailInput = useRef<HTMLInputElement>(null);
  const fieldToFocus = useRef<HTMLInputElement | null>(null);
  const refocusAfterLogout = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    async function restoreSession() {
      try {
        const response = await fetch("/api/auth/me", { signal: controller.signal });
        if (response.status === 401) return;
        if (!response.ok) throw new Error("Session lookup failed");
        const restoredRole = await readRole(response);
        if (!controller.signal.aborted) setRole(restoredRole);
      } catch {
        if (!controller.signal.aborted) setError(serviceError);
      } finally {
        if (!controller.signal.aborted) setOperation(null);
      }
    }
    void restoreSession();
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!role && refocusAfterLogout.current) {
      emailInput.current?.focus();
      refocusAfterLogout.current = false;
    }
  }, [role]);

  useEffect(() => {
    fieldToFocus.current?.focus();
    fieldToFocus.current = null;
  }, [fieldErrors]);

  function clearFieldError(field: LoginField) {
    setFieldErrors((current) => current[field] ? { ...current, [field]: undefined } : current);
  }

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (operation) return;
    const form = event.currentTarget;
    const email = form.elements.namedItem("email") as HTMLInputElement;
    const password = form.elements.namedItem("password") as HTMLInputElement;
    const errors: Partial<Record<LoginField, string>> = {};
    if (!email.value.trim()) errors.email = "Completează adresa de e-mail.";
    else if (email.validity.typeMismatch) errors.email = "Adresa de e-mail nu este validă.";
    if (!password.value) errors.password = "Completează parola.";

    const invalidField = errors.email ? email : errors.password ? password : null;
    setError(null);
    fieldToFocus.current = invalidField;
    setFieldErrors(errors);
    if (invalidField) return;

    setOperation("login");
    try {
      const response = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.value.trim(), password: password.value }),
      });
      if (response.status === 409) {
        const challenge: unknown = await response.json();
        if (typeof challenge === "object" && challenge !== null && "detail" in challenge
            && challenge.detail === "password_change_required") {
          setTemporary({ email: email.value.trim(), password: password.value });
          form.reset();
          return;
        }
      }
      if (!response.ok) {
        setError(loginError(response));
        return;
      }
      const signedInRole = await readRole(response);
      form.reset();
      setRole(signedInRole);
    } catch {
      setError(serviceError);
    } finally {
      setOperation(null);
    }
  }

  async function replacePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!temporary || operation) return;
    const form = new FormData(event.currentTarget);
    const password = String(form.get("new-password"));
    if (password !== form.get("confirm-password")) {
      setError("Parolele noi nu coincid.");
      return;
    }
    setOperation("change");
    setError(null);
    try {
      const response = await fetch("/api/auth/change-temporary-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: temporary.email, temporary_password: temporary.password, new_password: password }),
      });
      if (!response.ok) {
        setError(response.status === 401 ? "Parola temporară nu mai este valabilă. Revino la autentificare."
          : response.status === 422 ? "Alege o parolă nouă de cel puțin 12 caractere, diferită de cea temporară."
          : loginError(response));
        return;
      }
      const signedInRole = await readRole(response);
      setTemporary(null);
      setRole(signedInRole);
    } catch {
      setError(serviceError);
    } finally {
      setOperation(null);
    }
  }

  async function signOut() {
    if (operation) return;
    setOperation("logout");
    setError(null);
    try {
      const response = await fetch("/api/auth/logout", { method: "POST" });
      if (!response.ok && response.status !== 401) throw new Error("Logout failed");
      refocusAfterLogout.current = true;
      setRole(null);
    } catch {
      setError("Deconectarea nu a reușit. Încearcă din nou.");
    } finally {
      setOperation(null);
    }
  }

  const errorMessage = error && <p id="login-error" className="message error" role="alert">{error}</p>;
  const submitLabel = operation === "login"
    ? "Se verifică datele…"
    : operation === "restore" ? "Se verifică sesiunea…" : "Intră în cont";

  if (role) return <Portal role={role} onLogout={() => void signOut()} loggingOut={operation === "logout"} error={error} />;

  return (
    <>
      <header className="site-header">
        <div className="header-inner">
          <div className="brand"><span className="brand-mark" aria-hidden="true" />E-secretariat</div>
          <p className="institution">Universitatea „Lucian Blaga” din Sibiu</p>
        </div>
      </header>
      <main>
        <section className="card" aria-labelledby="heading">
          <h1 id="heading">{temporary ? "Schimbă parola temporară" : "Autentificare"}</h1>
          <p className="subtitle">{temporary ? "Alege o parolă de cel puțin 12 caractere pentru contul tău." : "Portalul de cereri al Facultății de Inginerie"}</p>
          {temporary ? <form method="post" onSubmit={replacePassword} aria-busy={operation === "change"}>
            <div className="field"><label htmlFor="new-password">Parolă nouă</label>
              <input id="new-password" name="new-password" type="password" autoComplete="new-password" autoFocus required minLength={12} maxLength={1024} /></div>
            <div className="field"><label htmlFor="confirm-password">Confirmă parola nouă</label>
              <input id="confirm-password" name="confirm-password" type="password" autoComplete="new-password" required minLength={12} maxLength={1024} /></div>
            {errorMessage}
            <button type="submit" disabled={operation === "change"}>Schimbă parola și intră în cont</button>
            <button type="button" disabled={operation === "change"} onClick={() => {
              setTemporary(null);
              setError(null);
            }}>Înapoi la autentificare</button>
          </form> : <form method="post" noValidate onSubmit={signIn} aria-busy={operation !== null}>
              <div className="field">
                <label htmlFor="email">Adresă de e-mail</label>
                <input
                  ref={emailInput}
                  id="email"
                  name="email"
                  type="email"
                  autoComplete="username"
                  required
                  aria-invalid={fieldErrors.email ? true : undefined}
                  aria-describedby={fieldErrors.email ? "email-error" : undefined}
                  onChange={() => clearFieldError("email")}
                />
                {fieldErrors.email && <p id="email-error" className="message error" role="alert">{fieldErrors.email}</p>}
              </div>
              <div className="field">
                <label htmlFor="password">Parolă</label>
                <input
                  id="password"
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  aria-invalid={fieldErrors.password ? true : undefined}
                  aria-describedby={fieldErrors.password ? "password-error" : undefined}
                  onChange={() => clearFieldError("password")}
                />
                {fieldErrors.password && <p id="password-error" className="message error" role="alert">{fieldErrors.password}</p>}
              </div>
              {errorMessage}
              <button type="submit" disabled={operation !== null} aria-describedby={error ? "login-error" : undefined}>
                {submitLabel}
              </button>
            </form>}
        </section>
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<LoginPage />);
