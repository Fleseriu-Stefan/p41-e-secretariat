import { expect, test, type Page } from "@playwright/test";

const profile = {
  name: "Mara Dobre", faculty: "engineering", program: "multimedia", study_cycle: "bachelor",
  field: "systems_engineering", study_year: 3, group: "31", matriculation_number: "DEMO-1",
  average: "9.40", credits: 60,
};
const options = Object.fromEntries([
  ["faculty", [{ value: "engineering", label: "Inginerie" }]],
  ["program", [{ value: "multimedia", label: "Ingineria Sistemelor Multimedia" }]],
  ["study_cycle", [{ value: "bachelor", label: "Licență" }]],
  ["field", [{ value: "systems_engineering", label: "Ingineria sistemelor" }]],
  ["study_year", [{ value: 3, label: "3" }]],
]);
const fields = [
  { key: "academic_year", label: "Anul universitar", kind: "academic_year" },
  { key: "points", label: "Număr de puncte", kind: "integer" },
  { key: "scholarship_types", label: "Tipul bursei", kind: "multi_select", options: [
    { value: "performance_ii", label: "Bursă de performanță II" },
    { value: "arts", label: "Bursă specială cultural-artistică" },
    { value: "volunteering", label: "Bursă specială de voluntariat și activități extracurriculare" },
    { value: "sports", label: "Bursă de performanță sportivă" },
  ] },
  { key: "declaration", label: "Declar că datele din cerere sunt corecte.", kind: "confirmation" },
  { key: "consent", label: "Sunt de acord cu prelucrarea datelor transmise prin acest formular.", kind: "confirmation" },
];
const certificate = { id: 130, code: "certificate", name: "Adeverință de student", status: "review", created_at: "2026-12-18T07:12:00", student: "Mara Dobre", version: 4, allowed_actions: ["forward", "reject"] };
const other = { ...certificate, id: 131, name: "Reexaminare", student: "Eric Sima", code: "reexamination", status: "submitted", created_at: "2026-12-21T07:12:00", allowed_actions: ["start_review"] };
const performance = { ...certificate, code: "performance", name: "Bursă · Anexa 5", approver: "Comisia de burse", allowed_actions: ["approve", "reject"] };
const exam = { id: 11, discipline: "Baze de date", exam_date: "2030-01-18" };

async function stubPortal(page: Page, role: "student" | "secretary" | "approver") {
  let schedule = [exam];
  const journal = [{ action: "submit", status: "submitted", actor: "Mara Dobre", role: "student", occurred_at: "2026-12-18T07:12:00" }];
  await page.route("**/api/**", async route => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    if (path === "/api/auth/me") return route.fulfill({ json: { role } });
    if (path === "/api/account") return route.fulfill({ json: { role, name: role === "student" ? "Mara Dobre" : "Iulia Mureșan" } });
    if (path === "/api/student/profile") return route.fulfill({ json: { profile, options } });
    if (path === "/api/student/request-types") return route.fulfill({ json: [{
      code: "performance", name: performance.name, form_schema: { fields, physical_fields: "CNP, serie și număr BI/CI, cont bancar", attachment: { label: "Document justificativ" } }, rules: [],
    }] });
    if (path === "/api/student/exam-schedule" || path === "/api/staff/exam-schedule") return route.fulfill({ json: schedule });
    if (path === "/api/staff/exam-schedule/11/delete") {
      schedule = [];
      return route.fulfill({ status: 204 });
    }
    if (path === "/api/student/requests" && method === "POST") return route.fulfill({ status: 201, json: { id: 130 } });
    if (path === "/api/student/requests") return route.fulfill({ json: [certificate] });
    if (path === "/api/staff/requests") return route.fulfill({ json: role === "approver" ? [performance] : [certificate, other] });
    if (path.endsWith("/actions")) {
      const action = route.request().postDataJSON().action;
      journal.push({ ...journal[0], action, status: "review", actor: "Iulia Mureșan", role });
      return route.fulfill({ json: { id: 130, status: "review" } });
    }
    if (path.endsWith("/130")) {
      const base = role === "approver" ? performance : certificate;
      return route.fulfill({ json: {
        ...base, profile, profile_labels: { program: "Ingineria Sistemelor Multimedia", faculty: "Inginerie", study_cycle: "Licență", field: "Ingineria sistemelor" },
        fields: role === "approver" ? { academic_year: "2026/2027", points: 120, scholarship_types: ["performance_ii"], declaration: true, consent: true } : { purpose: "Transport" },
        form_schema: { fields: role === "approver" ? fields : [{ key: "purpose", label: "Scopul adeverinței", kind: "text" }] },
        attachments: role === "approver" ? [{ id: 2, filename: "document.pdf", content_type: "application/pdf", size: 100 }] : [],
        events: journal,
      } });
    }
    return route.fulfill({ status: 404 });
  });
}

test("student uses a read-only account name and submits application choices", async ({ page }) => {
  await stubPortal(page, "student");
  await page.goto("/#cerere-noua");
  await expect(page.getByRole("heading", { name: "Cerere nouă" })).toBeVisible();
  const name = page.getByLabel("Numele și prenumele");
  await expect(name).toHaveValue("Mara Dobre");
  await expect(name).not.toBeEditable();
  await page.getByLabel("Anul universitar").fill("2026/2027");
  await page.getByLabel("Număr de puncte").fill("120");
  await page.getByRole("checkbox", { name: "Bursă de performanță II" }).check();
  await page.getByRole("checkbox", { name: "Bursă de performanță sportivă" }).check();
  await page.getByRole("checkbox", { name: "Declar că datele din cerere sunt corecte." }).check();
  await page.getByRole("checkbox", { name: "Sunt de acord cu prelucrarea datelor transmise prin acest formular." }).check();
  const submitted = page.waitForRequest(request => request.url().endsWith("/api/student/requests") && request.method() === "POST");
  await page.getByRole("button", { name: "Depune cererea" }).click();
  expect((await submitted).postData()).not.toContain("Mara Dobre");
  await expect(page.getByRole("heading", { name: "Cererile mele" })).toBeVisible();
});

test("secretary reads submissions and confirms exam deletion", async ({ page }) => {
  await stubPortal(page, "secretary");
  await page.goto("/#coada");
  await expect(page.getByRole("heading", { name: "Coada de lucru" })).toBeVisible();
  await expect(page.getByText("declarat de student, neverificat", { exact: true })).toHaveCount(2);
  await expect(page.getByRole("button", { name: "Trimite la decan" })).toBeVisible();
  await page.getByRole("button", { name: "Respinge" }).click();
  await expect(page.getByLabel("Motivul respingerii (obligatoriu)")).toHaveAttribute("required", "");
  await page.getByRole("link", { name: "Programarea examenelor" }).click();
  await expect(page.getByText("zi.lună.an")).toBeVisible();
  await page.getByRole("button", { name: "Șterge Baze de date" }).click();
  await expect(page.getByText("Ștergi programarea pentru Baze de date?")).toBeVisible();
  await page.getByRole("button", { name: "Confirmă ștergerea" }).click();
  await expect(page.getByText("Nu sunt examene programate.")).toBeVisible();
});

for (const [width, height] of [[360, 800], [1440, 900]]) {
  for (const [role, anchor, title, id] of [
    ["student", "cererile-mele", "Cererile mele", "DS-p41-my-requests"],
    ["student", "cerere-noua", "Cerere nouă", "DS-p41-new-request"],
    ["student", "profil", "Profilul de student", "DS-p41-student-profile"],
    ["secretary", "coada", "Coada de lucru", "DS-p41-secretary-queue"],
    ["approver", "coada", "Cereri de aprobat", "DS-p41-secretary-queue.approver"],
    ["secretary", "examene", "Programarea examenelor", "DS-p41-exam-schedule"],
  ] as const) {
    test(`matches ${id} at ${width}×${height}`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await stubPortal(page, role);
      await page.goto("/#" + anchor);
      await expect(page.getByRole("heading", { name: title, exact: true })).toBeVisible();
      await expect(page.locator(".account strong")).toHaveText(role === "student" ? "Mara Dobre" : "Iulia Mureșan");
      await expect(page.locator(".portal")).toHaveAttribute("aria-busy", "false");
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      if (process.env.P41_SCREENSHOT_DIR) {
        await page.screenshot({ path: `${process.env.P41_SCREENSHOT_DIR}/${id}.${width}x${height}.light.png`, fullPage: true });
      }
    });
  }
}
