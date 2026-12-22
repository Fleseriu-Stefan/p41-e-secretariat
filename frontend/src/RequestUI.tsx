import { useState } from "react";
import type { ReactNode } from "react";
import { api, formatDate, message, roleNames, statuses } from "./portal-api";
import type { Field, HistoryEvent, RequestDetails, Status, Value } from "./portal-api";

const actionNames: Record<string, string> = {
  submit: "A depus cererea", start_review: "A preluat cererea în verificare",
  forward: "A trimis cererea spre aprobare", approve: "A aprobat cererea",
  reject: "A respins cererea", issue: "A marcat cererea ca eliberată",
};

export function Heading({ title, description, children }: { title: string; description?: string; children?: ReactNode }) {
  return <header className="page-head"><div><h1>{title}</h1>{description && <p className="subtitle">{description}</p>}</div>{children}</header>;
}

export function Badge({ status }: { status: Status }) {
  const [label, tone] = statuses[status];
  return <span className={`status ${tone}`}>{label}</span>;
}

export function Feedback({ text, error = false }: { text: string | null | undefined; error?: boolean }) {
  return text ? <p className={`message ${error ? "error" : "success"}`} role={error ? "alert" : "status"}>{text}</p> : null;
}

export function LoadState({ error, reload, loading }: { error?: string; reload: () => void; loading: boolean }) {
  if (!error && !loading) return null;
  return <div className="panel stack">
    {error ? <><Feedback text={error} error /><div><button type="button" className="action secondary" onClick={reload}>Reîncearcă</button></div></>
      : <p className="muted">Se încarcă…</p>}
  </div>;
}

export function History({ events, approver }: { events: HistoryEvent[]; approver?: string | null }) {
  return <ol className="history">{events.map((event, index) => <li key={index}>
    <strong>{actionNames[event.action] ?? statuses[event.status][0]}{event.action === "forward" && approver ? ` · ${approver}` : ""}</strong>
    <p className="muted">{event.actor ?? roleNames[event.role]} · {event.role === "approver" && approver ? approver : roleNames[event.role]} · <time dateTime={event.occurred_at}>{formatDate(event.occurred_at, true)}</time></p>
    {event.reason && <p className="message error">Motivul respingerii: {event.reason}</p>}
  </li>)}</ol>;
}

const profileFields = [
  ["faculty", "Facultatea"], ["program", "Programul de studii"], ["study_cycle", "Ciclul de studii"],
  ["field", "Domeniul"], ["study_year", "Anul de studii"], ["group", "Grupa"],
  ["matriculation_number", "Numărul matricol"], ["average", "Media"], ["credits", "Credite din profil"],
] as const;

export function RequestFacts({ detail }: { detail: RequestDetails }) {
  const fields = detail.form_schema.fields ?? [];
  function display(value: Value, options?: Field["options"]) {
    if (Array.isArray(value)) return value.map(item => options?.find(option => option.value === item)?.label ?? item).join(", ");
    if (typeof value === "boolean") return value ? "Confirmat" : "Nu";
    return value;
  }
  return <section className="stack detail-section">
    <h3>Datele cererii</h3>
    <dl className="facts two-fields">
      {profileFields.map(([key, label]) => {
        const value = detail.profile[key];
        return value !== undefined && value !== null && <div key={key}><dt>{label}</dt><dd>{detail.profile_labels[key] ?? value}
          {(key === "average" || key === "credits") && <div className="muted">declarat de student, neverificat</div>}
        </dd></div>;
      })}
      {fields.map(field => {
        const value = detail.fields[field.key];
        if (value === undefined) return null;
        return <div key={field.key}><dt>{field.label}</dt><dd>{
          field.kind === "exam" ? String(detail.fields.discipline) :
            field.options?.find(option => option.value === value)?.label ?? display(value, field.options)
        }{field.key === "credits" && <div className="muted">declarat de student, neverificat</div>}</dd></div>;
      })}
      {typeof detail.fields.exam_date === "string" && <div><dt>Data examenului</dt><dd>{formatDate(detail.fields.exam_date)}</dd></div>}
      {detail.approver && <div><dt>Aprobator</dt><dd>{detail.approver}</dd></div>}
    </dl>
  </section>;
}

export function Attachments({ detail }: { detail: RequestDetails }) {
  const [error, setError] = useState<string>();
  async function download(path: string) {
    setError(undefined);
    try {
      const { url } = await api<{ url: string }>(path);
      const link = document.createElement("a");
      link.href = url;
      link.referrerPolicy = "no-referrer";
      link.click();
    } catch (failure) {
      setError(message(failure));
    }
  }

  return <section className="stack detail-section">
    <h3>Documente atașate</h3>
    <Feedback text={error} error />
    {detail.attachments.length ? <ul className="attachments">{detail.attachments.map(file => {
      const path = `/api/requests/${detail.id}/attachments/${file.id}`;
      return <li key={file.id}><a href={path} onClick={event => { event.preventDefault(); void download(path); }}>{file.filename}</a></li>;
    })}</ul> : <p className="muted">Niciun document atașat.</p>}
  </section>;
}
