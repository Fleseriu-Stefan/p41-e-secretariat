import { useEffect, useState } from "react";

export type Role = "student" | "secretary" | "approver" | "admin";
export const roleNames: Record<Role, string> = {
  student: "Student", secretary: "Secretariat", approver: "Aprobator · Decan sau comisie", admin: "Administrator",
};
export const statuses = {
  submitted: ["Depusă", "submitted"], review: ["În verificare", "review"],
  approved: ["Aprobată", "success"], rejected: ["Respinsă", "error"], issued: ["Eliberată", "success"],
} as const;
export type Status = keyof typeof statuses;
export type Action = "start_review" | "forward" | "approve" | "reject" | "issue";
export type Value = string | number | boolean | string[];
export type Option = { value: string | number | boolean; label: string };
export type Profile = {
  name: string | null; faculty: string | null; program: string | null; study_cycle: string | null;
  field: string | null; study_year: number | null; group: string | null;
  matriculation_number: string | null; average: string | null; credits: number | null;
};
export type ProfileResponse = { profile: Profile; options: Record<string, Option[]> };
export type Account = { name: string | null; role: Role };
export type Field = { key: string; label: string; kind: string; options?: Option[] };
export type FormSchema = { fields?: Field[]; physical_fields?: string; attachment?: { label: string } };
export type CatalogEntry = {
  name: string; code: string; form_schema: FormSchema;
  rules: Array<{ kind: string; when_field?: string; equals?: Value }>;
};
export type Exam = { id: number; discipline: string; exam_date: string };
export type RequestSummary = {
  id: number; name: string; code: string; status: Status; created_at: string;
};
export type StaffRow = RequestSummary & {
  student: string | null; approver: string | null; allowed_actions: Action[]; version: number;
};
export type HistoryEvent = {
  action: string; reason: string | null; actor: string | null; role: Role; status: Status; occurred_at: string;
};
export type RequestDetails = RequestSummary & {
  fields: Record<string, Value>; profile: Partial<Profile>; profile_labels: Record<string, string>;
  form_schema: FormSchema; approver: string | null; events: HistoryEvent[];
  attachments: { id: number; filename: string; content_type: string; size: number }[];
};
export type StaffDetail = RequestDetails & { allowed_actions: Action[]; version: number };

const errors: Record<string, string> = {
  account_already_exists: "Există deja un cont cu această adresă de e-mail.",
  account_not_found: "Contul nu mai este disponibil.",
  invalid_form_fields: "Verifică datele din formular și încearcă din nou.",
  invalid_profile_choice: "Verifică programul, ciclul și anul de studii.",
  profile_required: "Completează profilul înainte de a depune cererea.",
  exam_not_scheduled: "Programarea nu mai este disponibilă. Alege un examen din lista actualizată.",
  attachment_required: "Atașează fișa disciplinei.",
  invalid_attachment_type: "Alege un fișier PDF, JPG sau PNG valid.",
  attachment_too_large: "Fișierul trebuie să aibă cel mult 5 MB.",
  attachment_storage_unavailable: "Fișierul nu poate fi încărcat sau descărcat momentan. Încearcă din nou.",
  duplicate_discipline: "Există deja o programare pentru această disciplină.",
  invalid_exam: "Completează disciplina și alege o dată de azi sau din viitor.",
  stale_request: "Cererea a fost actualizată. Verifică noua stare înainte de a continua.",
  stale_selection: "Selecția s-a schimbat. Verifică cererile. Nicio cerere nu a fost aprobată.",
  transition_not_available: "Acțiunea nu mai este disponibilă pentru această cerere.",
  rejection_reason_required: "Scrie motivul respingerii.",
};

export class ApiError extends Error {
  constructor(public status: number, public detail: string) {
    super(errors[detail] ?? (
      status === 401 ? "Sesiunea a expirat. Deconectează-te și intră din nou în cont." :
      status === 403 ? "Nu ai acces la această operațiune." :
      status === 422 ? "Verifică datele și încearcă din nou." :
      "Operațiunea nu a reușit. Încearcă din nou."
    ));
  }
}

export function message(error: unknown) {
  return error instanceof ApiError ? error.message : "Serviciul nu este disponibil momentan. Încearcă din nou.";
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new ApiError(response.status, typeof body?.detail === "string" ? body.detail : "");
  }
  return response.status === 204 ? undefined as T : response.json();
}

export function post<T>(path: string, body?: unknown) {
  if (body instanceof FormData || body === undefined) {
    return api<T>(path, { method: "POST", body });
  }
  return api<T>(path, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
}

export function useApi<T>(path: string | null) {
  const [revision, setRevision] = useState(0);
  const [state, setState] = useState<{ path: string; revision: number; data?: T; error?: string }>();
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    void api<T>(path, { signal: controller.signal }).then(
      data => { if (!controller.signal.aborted) setState({ path, revision, data }); },
      error => { if (!controller.signal.aborted) setState({ path, revision, error: message(error) }); },
    );
    return () => controller.abort();
  }, [path, revision]);
  const active = state?.path === path && state.revision === revision ? state : undefined;
  return { data: active?.data, error: active?.error, loading: path !== null && !active, reload: () => setRevision(value => value + 1) };
}

const dayFormat = new Intl.DateTimeFormat("ro", { dateStyle: "medium", timeZone: "Europe/Bucharest" });
const momentFormat = new Intl.DateTimeFormat("ro", { dateStyle: "medium", timeStyle: "short", timeZone: "Europe/Bucharest" });

export function formatDate(value: string, withTime = false) {
  const timestamp = new Date(value.includes("T") && !/(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value + "Z" : value);
  return (withTime ? momentFormat : dayFormat).format(timestamp);
}

export function localToday() {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Europe/Bucharest", dateStyle: "short" }).format(new Date());
}
