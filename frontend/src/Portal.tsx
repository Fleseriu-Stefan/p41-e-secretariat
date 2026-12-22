import { useEffect, useState } from "react";
import { Feedback, Heading } from "./RequestUI";
import { roleNames, useApi } from "./portal-api";
import type { Account, Role } from "./portal-api";
import { ExamSchedule, StaffRequests } from "./StaffRequests";
import { MyRequests, NewRequest, StudentProfile } from "./StudentRequests";

const studentLinks = [["cererile-mele", "Cererile mele"], ["profil", "Profil"]] as const;
const secretaryLinks = [["coada", "Coada de lucru"], ["examene", "Programarea examenelor"]] as const;
const approverLinks = [["coada", "Cereri de aprobat"]] as const;

export function Portal({ role, onLogout, loggingOut, error }: {
  role: Role; onLogout: () => void; loggingOut: boolean; error: string | null;
}) {
  const account = useApi<Account>("/api/account");
  const [route, setRoute] = useState(() => location.hash.slice(1));
  const [submitted, setSubmitted] = useState<number | null>(null);

  useEffect(() => {
    function onNavigate() {
      const next = location.hash.slice(1);
      setRoute(next);
      if (next !== "cererile-mele") setSubmitted(null);
    }
    window.addEventListener("hashchange", onNavigate);
    return () => window.removeEventListener("hashchange", onNavigate);
  }, []);

  const links = role === "student" ? studentLinks : role === "secretary" ? secretaryLinks
    : role === "approver" ? approverLinks : [];
  const fallback = links[0]?.[0] ?? "";
  const eligible = links.some(([key]) => key === route) || (role === "student" && route === "cerere-noua");
  const active = eligible ? route : fallback;

  return <>
    <header className="site-header portal-header"><div className="header-inner">
      <a className="brand" href={`#${fallback}`}><span className="brand-mark" aria-hidden="true" />E-secretariat</a>
      {links.length > 0 && <nav aria-label="Meniu principal">
        {links.map(([key, label]) => <a key={key} href={`#${key}`} aria-current={key === active ? "page" : undefined}>{label}</a>)}
      </nav>}
      <div className="account">
        <div><strong>{account.data?.name ?? (account.loading ? "Se încarcă…" : "Contul meu")}</strong><span role="status">{roleNames[role]}</span></div>
        <button type="button" className="sign-out" onClick={onLogout} disabled={loggingOut}>
          {loggingOut ? "Se închide sesiunea…" : "Deconectare"}
        </button>
      </div>
    </div></header>
    {(error || account.error) && <div className="portal"><Feedback text={error ?? account.error} error /></div>}
    {active === "cererile-mele" && <MyRequests submittedId={submitted} />}
    {active === "cerere-noua" && <NewRequest onSubmitted={id => {
      setSubmitted(id);
      location.hash = "cererile-mele";
    }} />}
    {active === "profil" && <StudentProfile />}
    {active === "coada" && <StaffRequests approver={role === "approver"} />}
    {active === "examene" && <ExamSchedule />}
    {role === "admin" && <main className="portal"><Heading title="Administrare" /></main>}
  </>;
}
