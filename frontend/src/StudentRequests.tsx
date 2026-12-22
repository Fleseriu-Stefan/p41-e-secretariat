import { useState } from "react";
import type { FormEvent } from "react";
import { Attachments, Badge, Feedback, Heading, History, LoadState } from "./RequestUI";
import {
  ApiError, formatDate, message, post, useApi,
} from "./portal-api";
import type {
  CatalogEntry, Exam, Field, Profile, ProfileResponse, RequestDetails, RequestSummary, Value,
} from "./portal-api";

const profileInputs = [
  ["faculty", "Facultatea"], ["program", "Programul de studii"], ["study_cycle", "Ciclul de studii"],
  ["field", "Domeniul"], ["study_year", "Anul de studii"], ["group", "Grupa"],
  ["matriculation_number", "Numărul matricol"], ["average", "Media declarată"], ["credits", "Credite declarate"],
] as const;

export function StudentProfile() {
  const request = useApi<ProfileResponse>("/api/student/profile");
  const [notice, setNotice] = useState<{ text: string; error: boolean }>();
  const [pending, setPending] = useState(false);
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const data = Object.fromEntries(profileInputs.map(([key]) => [key, form.get(key)]));
    setPending(true);
    setNotice(undefined);
    try {
      await post("/api/student/profile", {
        ...data, study_year: Number(data.study_year), credits: Number(data.credits),
        average: String(data.average).replace(",", "."),
      });
      setNotice({ text: "Profilul a fost salvat.", error: false });
    } catch (error) {
      setNotice({ text: message(error), error: true });
    } finally {
      setPending(false);
    }
  }

  return <main className="portal" aria-busy={request.loading || pending}>
    <Heading title="Profilul de student" description="Completează datele de studii. Le folosim pentru a precompleta cererile." />
    <LoadState {...request} />
    {request.data && <div className="split"><form className="panel stack" onSubmit={save}>
      <div className="field"><label htmlFor="profile-name">Numele și prenumele</label>
        <input id="profile-name" readOnly value={request.data.profile.name ?? ""} /></div>
      <div className="two-fields">{profileInputs.map(([key, label]) => {
        const choices = request.data?.options[key];
        const value = request.data?.profile[key] ?? "";
        return <div key={key} className="field"><label htmlFor={key}>{label}</label>{choices ?
          <select id={key} name={key} defaultValue={value} required>
            <option value="">Alege…</option>
            {choices.map(option => <option key={String(option.value)} value={String(option.value)}>{option.label}</option>)}
          </select> : <input
            id={key} name={key} defaultValue={value} required
            type={key === "credits" ? "number" : "text"}
            min={key === "credits" ? 0 : undefined}
            inputMode={key === "average" ? "decimal" : undefined}
            pattern={key === "average" ? "(?:[1-9](?:[.,][0-9]{1,2})?|10(?:[.,]0{1,2})?)" : undefined}
            maxLength={key === "group" ? 32 : 64}
          />}
        </div>;
      })}</div>
      <Feedback text={notice?.text} error={notice?.error} />
      <div className="row"><button className="action" disabled={pending}>Salvează profilul</button>
        <a className="action secondary" href="#cerere-noua">Mergi la cerere</a></div>
    </form></div>}
  </main>;
}

function FieldControl({ field, exams, updateOrigin }: {
  field: Field; exams: Exam[]; updateOrigin: (flag: boolean) => void;
}) {
  if (field.kind === "confirmation") {
    return <label className="check"><input name={field.key} type="checkbox" required />{field.label}</label>;
  }
  if (field.kind === "multi_select") {
    return <fieldset><legend>{field.label}</legend><p className="muted">Alege una sau mai multe opțiuni.</p>
      {field.options?.map(option => <label key={String(option.value)} className="check">
        <input name={field.key} type="checkbox" value={String(option.value)} />{option.label}
      </label>)}
    </fieldset>;
  }
  const id = "form-" + field.key;
  return <div className="field"><label htmlFor={id}>{field.label}</label>
    {field.kind === "exam" ? <select id={id} name={field.key} required defaultValue="">
      <option value="">Alege un examen programat…</option>
      {exams.map(exam => <option key={exam.id} value={exam.id}>{exam.discipline} · {formatDate(exam.exam_date)}</option>)}
    </select> : field.kind === "flag" ? <select id={id} name={field.key} required defaultValue=""
      onChange={event => updateOrigin(event.target.value === "true")}>
      <option value="">Alege…</option>
      {field.options?.map(option => <option key={String(option.value)} value={String(option.value)}>{option.label}</option>)}
    </select> : field.kind === "textarea" ? <textarea id={id} name={field.key} rows={3} maxLength={500} required />
      : <input id={id} name={field.key} required type={field.kind === "integer" ? "number" : "text"}
        min={field.kind === "integer" ? 0 : undefined} step={field.kind === "integer" ? 1 : undefined}
        pattern={field.kind === "academic_year" ? "[0-9]{4}/[0-9]{4}" : field.kind === "decimal" ? "(?:[1-9](?:[.,][0-9]{1,2})?|10(?:[.,]0{1,2})?)" : undefined}
        placeholder={field.kind === "academic_year" ? "2026/2027" : undefined}
        inputMode={field.kind === "decimal" ? "decimal" : undefined}
        maxLength={160} />}
  </div>;
}

function EntryForm({ entry, profile, exams, onSubmitted, reloadExams }: {
  entry: CatalogEntry; profile: Profile; exams: Exam[]; onSubmitted: (id: number) => void; reloadExams: () => void;
}) {
  const [external, setExternal] = useState(false);
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);
  const schema = entry.form_schema;
  const fields = schema.fields ?? [];
  const needsExam = fields.some(field => field.kind === "exam");
  const attachmentRule = entry.rules.find(rule => rule.kind === "require_attachment");
  const attachmentRequired = Boolean(attachmentRule && external === attachmentRule.equals);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const values: Record<string, Value> = {};
    for (const field of fields) {
      const value = String(form.get(field.key) ?? "");
      switch (field.kind) {
        case "integer":
        case "exam": values[field.key] = Number(value); break;
        case "confirmation": values[field.key] = form.has(field.key); break;
        case "flag": values[field.key] = value === "true"; break;
        case "decimal": values[field.key] = value.replace(",", "."); break;
        case "multi_select": {
          const selected = form.getAll(field.key).map(String);
          if (!selected.length) {
            setError("Alege cel puțin un tip de bursă.");
            return;
          }
          values[field.key] = selected;
          break;
        }
        default: values[field.key] = value;
      }
    }
    const exam = exams.find(item => item.id === values.exam_id);
    if (exam) values.exam_date = exam.exam_date;
    const upload = form.get("attachment");
    if (upload instanceof File && upload.size > 5_000_000) {
      setError("Fișierul trebuie să aibă cel mult 5 MB.");
      return;
    }
    const body = new FormData();
    body.set("payload", JSON.stringify({ type: entry.code, fields: values }));
    if (upload instanceof File && upload.name) body.set("attachment", upload);
    setError(undefined);
    setPending(true);
    try {
      const result = await post<{ id: number }>("/api/student/requests", body);
      onSubmitted(result.id);
    } catch (failure) {
      setError(message(failure));
      if (failure instanceof ApiError && failure.detail === "exam_not_scheduled") reloadExams();
    } finally {
      setPending(false);
    }
  }

  return <form className="stack" onSubmit={submit} aria-busy={pending}>
    <div className="field"><label htmlFor="request-name">Numele și prenumele</label>
      <input id="request-name" value={profile.name ?? ""} readOnly /></div>
    {fields.map(field => <FieldControl key={field.key} field={field} exams={exams} updateOrigin={setExternal} />)}
    {needsExam && !exams.length && <p className="message">Nu sunt examene programate pentru reexaminare.</p>}
    {schema.physical_fields && <p className="message"><strong>{schema.physical_fields}</strong><br />se completează la depunerea fizică</p>}
    {schema.attachment && <div className="field">
      <label htmlFor="attachment">{schema.attachment.label}{attachmentRequired ? " (obligatorie)" : " (opțional)"}</label>
      <input type="file" id="attachment" name="attachment" accept=".pdf,.jpg,.jpeg,.png" required={attachmentRequired} aria-describedby="attachment-hint" />
      <p className="muted" id="attachment-hint">PDF, JPG sau PNG, maximum 5 MB. Datele de identitate și documentele bancare se depun fizic.</p>
    </div>}
    <Feedback text={error} error />
    <div className="row"><button className="action" disabled={pending || (needsExam && !exams.length)}>Depune cererea</button>
      <a className="action secondary" href="#cererile-mele">Înapoi la cereri</a></div>
  </form>;
}

export function NewRequest({ onSubmitted }: { onSubmitted: (id: number) => void }) {
  const profile = useApi<ProfileResponse>("/api/student/profile");
  const catalog = useApi<CatalogEntry[]>("/api/student/request-types");
  const [code, setCode] = useState("");
  const entry = catalog.data?.find(item => item.code === code) ?? catalog.data?.[0];
  const exams = useApi<Exam[]>(entry?.code === "reexamination" ? "/api/student/exam-schedule" : null);
  const currentProfile = profile.data?.profile;
  const complete = currentProfile && Object.values(currentProfile).every(value => value !== null);
  return <main className="portal" aria-busy={profile.loading || catalog.loading || exams.loading}>
    <Heading title="Cerere nouă" description="Alege tipul cererii și completează formularul." />
    <LoadState {...profile} /><LoadState {...catalog} />
    {currentProfile && !complete && <div className="panel stack">
      <p>Completează profilul înainte de a depune cererea.</p>
      <div><a className="action" href="#profil">Completează profilul</a></div>
    </div>}
    {currentProfile && complete && entry && <div className="split">
      <section className="panel stack">
        <div className="field"><label htmlFor="request-type">Tipul cererii</label>
          <select id="request-type" value={entry.code} onChange={event => setCode(event.target.value)}>
            {catalog.data?.map(item => <option key={item.code} value={item.code}>{item.name}</option>)}
          </select>
        </div>
        <LoadState {...exams} />
        <EntryForm key={entry.code} entry={entry} profile={currentProfile} exams={exams.data ?? []} reloadExams={exams.reload} onSubmitted={onSubmitted} />
      </section>
      <aside className="panel stack"><h2>Date din profil</h2>
        <dl className="facts">{profileInputs.map(([key, label]) => <div key={key}><dt>{label}</dt>
          <dd>{profile.data?.options[key]?.find(option => option.value === currentProfile[key])?.label ?? currentProfile[key]}</dd></div>)}</dl>
        <div><a className="action secondary" href="#profil">Vezi profilul</a></div>
      </aside>
    </div>}
  </main>;
}

export function MyRequests({ submittedId }: { submittedId: number | null }) {
  const list = useApi<RequestSummary[]>("/api/student/requests");
  const [selection, setSelection] = useState<number>();
  const selected = list.data?.find(row => row.id === (selection ?? submittedId)) ?? list.data?.[0];
  const detail = useApi<RequestDetails>(selected ? `/api/student/requests/${selected.id}` : null);
  return <main className="portal" aria-busy={list.loading || detail.loading}>
    <Heading title="Cererile mele" description="Vezi starea și istoricul cererilor depuse.">
      <a className="action" href="#cerere-noua">Cerere nouă</a>
    </Heading>
    {submittedId && <Feedback text="Cererea a fost depusă." />}
    <LoadState {...list} />
    {list.data && <div className="split">
      <section className="panel stack"><h2>Cereri depuse</h2>
        {list.data.length ? <ul className="records">{list.data.map(row => <li className="row spread" key={row.id}>
          <div><button type="button" className="record-link" aria-current={row.id === selected?.id ? "true" : undefined}
            onClick={() => setSelection(row.id)}>{row.name}</button>
            <p className="muted">Cererea #{row.id} · {formatDate(row.created_at)}</p></div><Badge status={row.status} />
        </li>)}</ul> : <p className="muted">Cererile apar aici după ce le depui.</p>}
      </section>
      <LoadState {...detail} />
      {detail.data && <section className="panel stack"><div className="row spread">
        <p className="muted">Cererea #{detail.data.id}</p><Badge status={detail.data.status} /></div>
        <h2>{detail.data.name}</h2><h3>Istoric</h3><History events={detail.data.events} approver={detail.data.approver} />
        {detail.data.attachments.length > 0 && <Attachments key={detail.data.id} detail={detail.data} />}
      </section>}
    </div>}
  </main>;
}
