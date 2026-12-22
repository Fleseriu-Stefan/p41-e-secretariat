import { useState } from "react";
import type { FormEvent } from "react";
import { Feedback, Heading, LoadState } from "./RequestUI";
import { formatDate, message, post, roleNames, useApi } from "./portal-api";
import type { Role } from "./portal-api";

type AdminAccount = { id: number; name: string | null; email: string; role: Role };
type Issued = AdminAccount & { temporary_password: string; temporary_password_expires_at: string };
const path = "/api/admin/accounts";

export function AccountAdmin() {
  const list = useApi<AdminAccount[]>(path);
  const [reset, setReset] = useState<AdminAccount>();
  const [issued, setIssued] = useState<Issued>();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form));
    setPending(true);
    setError(undefined);
    try {
      setIssued(await post<Issued>(path, values));
      form.reset();
      list.reload();
    } catch (failure) {
      setError(message(failure));
    } finally {
      setPending(false);
    }
  }

  async function replace() {
    if (!reset) return;
    setPending(true);
    setError(undefined);
    try {
      setIssued(await post<Issued>(`${path}/${reset.id}/temporary-password`));
      setReset(undefined);
    } catch (failure) {
      setError(message(failure));
    } finally {
      setPending(false);
    }
  }

  return <main className="portal" aria-busy={list.loading || pending}>
    <Heading title="Conturi" description="Creează conturi pentru participanții la pilot și emite parole temporare." />
    <div className="split">
      <section className="panel stack">
        <h2>Conturi existente</h2>
        <LoadState {...list} />
        {list.data && (list.data.length ? <ul className="records">{list.data.map(account => <li className="row spread" key={account.id}>
          <div><strong>{account.name ?? account.email}</strong>
            <p className="muted">{account.email}</p><p className="muted">{roleNames[account.role]}</p></div>
          <button type="button" className="action secondary" disabled={pending}
            onClick={() => { setReset(account); setIssued(undefined); setError(undefined); }}>Emite o parolă temporară</button>
        </li>)}</ul> : <p className="muted">Conturile create apar aici.</p>)}
        {reset && <section className="stack detail-section" aria-label="Confirmarea emiterii">
          <h3>Emiți o nouă parolă pentru {reset.name ?? reset.email}?</h3>
          <p>Sesiunile active ale contului se vor închide.</p>
          <div className="row"><button className="action" type="button" disabled={pending} onClick={() => void replace()}>Confirmă emiterea</button>
            <button type="button" className="action secondary" disabled={pending} onClick={() => setReset(undefined)}>Anulează</button></div>
        </section>}
      </section>
      <section className="panel stack">
        <form className="stack" onSubmit={create}>
          <h2>Creează un cont</h2>
          <div className="field"><label htmlFor="account-full-name">Numele și prenumele</label>
            <input id="account-full-name" name="name" required maxLength={160} /></div>
          <div className="field"><label htmlFor="account-email">Adresă de e-mail</label>
            <input id="account-email" name="email" type="email" maxLength={254} required /></div>
          <div className="field"><label htmlFor="account-kind">Rol</label>
            <select id="account-kind" name="role" defaultValue="student">
              {Object.entries(roleNames).map(([role, label]) => <option key={role} value={role}>{label}</option>)}
            </select>
          </div>
          <div><button className="action" disabled={pending}>Creează contul</button></div>
        </form>
        <Feedback text={error} error />
        {issued && <div className="stack detail-section">
          <div className="field"><label htmlFor="issued-password">Parolă temporară</label>
            <input id="issued-password" value={issued.temporary_password} autoComplete="off" readOnly aria-describedby="password-expiry" /></div>
          <p className="muted" id="password-expiry">Contul {issued.email} trebuie să își schimbe parola înainte de {formatDate(issued.temporary_password_expires_at, true)}. Copiază parola acum.</p>
          <div><button type="button" className="action secondary" onClick={() => setIssued(undefined)}>Ascunde parola</button></div>
        </div>}
      </section>
    </div>
  </main>;
}
