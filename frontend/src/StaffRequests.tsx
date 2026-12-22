import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import { Attachments, Badge, Feedback, Heading, History, LoadState, RequestFacts } from "./RequestUI";
import {
  ApiError, formatDate, localToday, message, post, statuses, useApi,
} from "./portal-api";
import type { Action, Exam, StaffDetail, StaffRow } from "./portal-api";

const requestTypes = [
  ["certificate", "Adeverință de student"], ["social", "Bursă socială"],
  ["performance", "Bursă · Anexa 5"], ["reexamination", "Reexaminare"],
  ["equivalence", "Echivalare de credite"],
];
const actionLabels: Record<Action, string> = {
  start_review: "Preia în verificare", forward: "Trimite la comisie", approve: "Aprobă cererea",
  reject: "Respinge", issue: "Marchează ca eliberată",
};

export function StaffRequests({ approver }: { approver: boolean }) {
  const [type, setType] = useState("");
  const [status, setStatus] = useState("");
  const [selectedId, setSelectedId] = useState<number>();
  const [selected, setSelected] = useState<number[]>([]);
  const [notice, setNotice] = useState<{ text: string; error: boolean }>();
  const [pending, setPending] = useState(false);
  const filters = new URLSearchParams();
  if (type) filters.set("type", type);
  if (status) filters.set("status", status);
  const list = useApi<StaffRow[]>("/api/staff/requests" + (filters.size ? "?" + filters : ""));
  const active = list.data?.find(row => row.id === selectedId) ?? list.data?.[0];
  const detail = useApi<StaffDetail>(active ? `/api/staff/requests/${active.id}` : null);
  const focusRequest = useRef<number | null>(null);
  useEffect(() => {
    if (detail.data && detail.data.id === focusRequest.current) {
      focusRequest.current = null;
      document.getElementById("staff-detail-heading")?.focus();
    }
  }, [detail.data]);

  function openRequest(id: number) {
    if (detail.data?.id === id) document.getElementById("staff-detail-heading")?.focus();
    else {
      focusRequest.current = id;
      setSelectedId(id);
    }
  }


  function refresh() {
    setSelected([]);
    list.reload();
    detail.reload();
  }
  async function bulkApprove() {
    const items = (list.data ?? []).filter(row => selected.includes(row.id))
      .map(row => ({ id: row.id, version: row.version }));
    if (!items.length) return;
    setPending(true);
    setNotice(undefined);
    try {
      const result = await post<{ approved: number }>("/api/staff/requests/bulk-approve", { items });
      setNotice({ text: result.approved === 1 ? "O cerere aprobată." : `${result.approved} cereri aprobate.`, error: false });
      refresh();
    } catch (error) {
      setNotice({ text: message(error), error: true });
      if (error instanceof ApiError && error.status === 409) refresh();
    } finally {
      setPending(false);
    }
  }

  return <main className="portal" aria-busy={list.loading || detail.loading || pending}>
    <Heading title={approver ? "Cereri de aprobat" : "Coada de lucru"} description={approver ?
      "Verifică cererile transmise de secretariat și înregistrează decizia." :
      "Preia cererile, verifică dosarele și înregistrează eliberarea."} />
    <div className="split queue-grid">
      <section className="panel stack">
        <h2>Cereri</h2>
        <div className="two-fields">
          <div className="field"><label htmlFor="filter-type">Tipul cererii</label>
            <select id="filter-type" value={type} onChange={event => { setType(event.target.value); setSelected([]); }}>
              <option value="">Toate tipurile</option>
              {requestTypes.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
            </select>
          </div>
          <div className="field"><label htmlFor="filter-status">Stare</label>
            <select id="filter-status" value={status} onChange={event => { setStatus(event.target.value); setSelected([]); }}>
              <option value="">Toate stările</option>
              {Object.entries(statuses).map(([code, [label]]) => <option key={code} value={code}>{label}</option>)}
            </select>
          </div>
        </div>
        {!approver && <div className="row spread">
          <p className="muted">{selected.length === 1 ? "O cerere selectată" : `${selected.length} cereri selectate`}</p>
          <button type="button" className="action" disabled={pending || !selected.length} onClick={() => void bulkApprove()}>Aprobă cererile selectate</button>
        </div>}
        <Feedback text={notice?.text} error={notice?.error} />
        <LoadState {...list} />
        {list.data && (list.data.length ? <ul className="records">{list.data.map(row => <li className="queue-record" key={row.id}>
          <div className="row">
            {!approver && row.allowed_actions.includes("approve") && <label className="check">
              <input type="checkbox" checked={selected.includes(row.id)} aria-label={`Selectează cererea ${row.id} · ${row.student ?? ""}`}
                onChange={event => setSelected(event.target.checked ? [...selected, row.id] : selected.filter(id => id !== row.id))} />
            </label>}
            <div>
              <button type="button" className="record-link" aria-current={row.id === active?.id ? "true" : undefined}
                onClick={() => openRequest(row.id)}>{row.student ?? `Cererea #${row.id}`}</button>
              <p className="muted">{row.name}{row.approver && row.status === "review" ? ` · ${row.approver}` : ""}</p>
              <p className="muted">#{row.id} · Depusă la <time dateTime={row.created_at}>{formatDate(row.created_at)}</time></p>
            </div>
          </div><Badge status={row.status} />
        </li>)}</ul> : <p className="muted">Nu există cereri pentru filtrele alese.</p>)}
      </section>
      <LoadState {...detail} />
      {detail.data && <StaffRequestDetail key={detail.data.id} detail={detail.data}
        onChange={refresh} report={setNotice} />}
    </div>
  </main>;
}

function StaffRequestDetail({ detail, onChange, report }: {
  detail: StaffDetail;
  onChange: () => void;
  report: (notice: { text: string; error: boolean }) => void;
}) {
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string>();
  async function perform(action: Action) {
    if (action === "reject" && !reason.trim()) {
      setError("Scrie motivul respingerii.");
      return;
    }
    setPending(true);
    setError(undefined);
    try {
      await post(`/api/staff/requests/${detail.id}/actions`, {
        action, reason: action === "reject" ? reason.trim() : null, version: detail.version,
      });
      setRejecting(false);
      report({ text: "Starea cererii a fost actualizată.", error: false });
      onChange();
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409) {
        report({ text: message(failure), error: true });
        onChange();
      } else {
        setError(message(failure));
      }
    } finally {
      setPending(false);
    }
  }
  return <section className="panel stack" aria-busy={pending}>
    <div className="row spread"><p className="muted">Cererea #{detail.id}</p><Badge status={detail.status} /></div>
    <div><h2 id="staff-detail-heading" tabIndex={-1}>{detail.name}</h2><p className="subtitle">{detail.profile.name}</p></div>
    <p className="muted">{[
      detail.profile_labels.program, detail.profile.study_year && `Anul ${detail.profile.study_year}`,
      detail.profile.group && `Grupa ${detail.profile.group}`,
    ].filter(Boolean).join(" · ")}</p>
    <RequestFacts detail={detail} />
    <Attachments detail={detail} />
    <section className="stack detail-section"><h3>Istoric</h3><History events={detail.events} approver={detail.approver} /></section>
    <Feedback text={error} error />
    <div className="row">{detail.allowed_actions.map(action => <button key={action} type="button"
      className={action === "reject" ? "action secondary" : "action"} disabled={pending}
      onClick={() => action === "reject" ? setRejecting(true) : void perform(action)}>
      {action === "forward" && detail.code === "certificate" ? "Trimite la decan" : actionLabels[action]}
    </button>)}</div>
    {rejecting && <form className="stack" onSubmit={event => { event.preventDefault(); void perform("reject"); }}>
      <div className="field"><label htmlFor="rejection-reason">Motivul respingerii (obligatoriu)</label>
        <textarea id="rejection-reason" value={reason} onChange={event => setReason(event.target.value)} autoFocus required rows={3} maxLength={500}
          aria-describedby="reason-hint" /><p className="muted" id="reason-hint">Studentul va vedea motivul în istoricul cererii.</p>
      </div>
      <div className="row"><button className="action" disabled={pending}>Confirmă respingerea</button>
        <button className="action secondary" type="button" onClick={() => setRejecting(false)}>Anulează</button></div>
    </form>}
  </section>;
}

export function ExamSchedule() {
  const path = "/api/staff/exam-schedule";
  const list = useApi<Exam[]>(path);
  const [editing, setEditing] = useState<Exam>();
  const [removing, setRemoving] = useState<Exam>();
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState<{ text: string; error: boolean }>();

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    setNotice(undefined);
    setPending(true);
    try {
      await post(editing ? `${path}/${editing.id}` : path, data);
      form.reset();
      setEditing(undefined);
      list.reload();
      setNotice({ text: "Programarea a fost salvată.", error: false });
    } catch (error) {
      setNotice({ text: message(error), error: true });
    } finally {
      setPending(false);
    }
  }

  async function remove() {
    if (!removing) return;
    setPending(true);
    setNotice(undefined);
    try {
      await post(`${path}/${removing.id}/delete`);
      if (editing?.id === removing.id) setEditing(undefined);
      setRemoving(undefined);
      list.reload();
      setNotice({ text: "Programarea a fost ștearsă.", error: false });
    } catch (error) {
      setNotice({ text: message(error), error: true });
    } finally {
      setPending(false);
    }
  }

  return <main className="portal" aria-busy={list.loading || pending}>
    <Heading title="Programarea examenelor" description="Studenții pot cere reexaminarea după ce programezi un examen pentru disciplina aleasă." />
    <div className="split">
      <section className="panel stack"><h2>Examene programate</h2>
        <LoadState {...list} />
        <Feedback text={notice?.text} error={notice?.error} />
        {list.data && (list.data.length ? <ul className="records">{list.data.map(exam => <li className="row spread" key={exam.id}>
          <div><strong>{exam.discipline}</strong><p className="muted">{formatDate(exam.exam_date)}</p></div>
          <div className="row"><button className="action secondary" type="button" aria-label={`Editează ${exam.discipline}`}
            disabled={pending} onClick={() => { setEditing(exam); setRemoving(undefined); }}>Editează</button>
            <button className="action secondary" type="button" aria-label={`Șterge ${exam.discipline}`}
              disabled={pending} onClick={() => setRemoving(exam)}>Șterge</button></div>
        </li>)}</ul> : <p className="muted">Nu sunt examene programate.</p>)}
        {removing && <div className="stack detail-section" aria-label="Confirmarea ștergerii">
          <strong>Ștergi programarea pentru {removing.discipline}?</strong>
          <p>Cererile deja depuse păstrează data examenului.</p>
          <div className="row"><button className="action" type="button" disabled={pending} onClick={() => void remove()}>Confirmă ștergerea</button>
            <button className="action secondary" type="button" disabled={pending} onClick={() => setRemoving(undefined)}>Anulează</button></div>
        </div>}
      </section>
      <form className="panel stack" key={editing?.id ?? "new"} onSubmit={save}>
        <h2>{editing ? "Editează examenul" : "Adaugă un examen"}</h2>
        <div className="field"><label htmlFor="discipline">Disciplina</label>
          <input id="discipline" name="discipline" required maxLength={160} defaultValue={editing?.discipline} /></div>
        <div className="field"><label htmlFor="exam-date">Data examenului</label>
          <input id="exam-date" name="exam_date" type="date" min={localToday()} defaultValue={editing?.exam_date} required aria-describedby="date-format" />
          <p className="muted" id="date-format">zi.lună.an</p>
        </div>
        <div className="row"><button className="action" disabled={pending}>Salvează programarea</button>
          {editing && <button className="action secondary" type="button" onClick={() => setEditing(undefined)}>Anulează editarea</button>}</div>
      </form>
    </div>
  </main>;
}
