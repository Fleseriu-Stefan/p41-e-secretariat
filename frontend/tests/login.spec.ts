import { expect, test } from "@playwright/test";

test.beforeEach(async ({ page }) => {
  await page.route("**/api/auth/me", (route) => route.fulfill({ status: 401 }));
});

test("validates an empty login in Romanian before sending a request", async ({ page }) => {
  let loginRequests = 0;
  await page.route("**/api/auth/login", (route) => {
    loginRequests += 1;
    return route.fulfill({ status: 422 });
  });
  await page.goto("/");

  const email = page.getByLabel("Adresă de e-mail");
  const password = page.getByLabel("Parolă");
  const submit = page.getByRole("button", { name: "Intră în cont" });
  await submit.click();

  await expect(page.getByText("Completează adresa de e-mail.", { exact: true })).toBeVisible();
  await expect(page.getByText("Completează parola.", { exact: true })).toBeVisible();
  await expect(email).toHaveAccessibleDescription("Completează adresa de e-mail.");
  await expect(password).toHaveAccessibleDescription("Completează parola.");
  await expect(email).toHaveAttribute("aria-invalid", "true");
  await expect(password).toHaveAttribute("aria-invalid", "true");
  await expect(email).toBeFocused();
  await expect(page.locator("form")).toHaveAttribute("novalidate", "");

  await email.fill("invalid-email");
  await submit.click();
  await expect(page.getByText("Adresa de e-mail nu este validă.", { exact: true })).toBeVisible();
  await expect(email).toHaveAccessibleDescription("Adresa de e-mail nu este validă.");
  expect(loginRequests).toBe(0);
});

test("submits by keyboard, keeps a pending state, and clears the session on logout", async ({ page }) => {
  let releaseLogin!: () => void;
  const pending = new Promise<void>((resolve) => { releaseLogin = resolve; });
  let emailSent: string | undefined;
  await page.route("**/api/auth/login", async (route) => {
    emailSent = route.request().postDataJSON().email;
    await pending;
    await route.fulfill({ json: { role: "approver" } });
  });
  await page.route("**/api/auth/logout", (route) => route.fulfill({ status: 204 }));
  await page.route("**/api/account", route => route.fulfill({ json: { role: "approver", name: "Aprobator demo" } }));
  await page.route("**/api/staff/requests", route => route.fulfill({ json: [] }));

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Autentificare" })).toBeVisible();
  await expect(page.getByLabel("Adresă de e-mail")).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.getByLabel("Adresă de e-mail")).toBeFocused();
  await page.getByLabel("Adresă de e-mail").fill("demo@example.invalid");
  const password = page.getByLabel("Parolă");
  await password.fill("browser-test-only");
  await password.press("Enter");
  try {
    await expect(page.getByRole("button", { name: "Se verifică datele…" })).toBeDisabled();
  } finally {
    releaseLogin();
  }
  await expect(page.getByRole("status")).toContainText("Decan");
  expect(emailSent).toBe("demo@example.invalid");
  await page.getByRole("button", { name: "Deconectare" }).click();
  await expect(page.getByLabel("Parolă")).toHaveValue("");
  await expect(page.getByLabel("Adresă de e-mail")).toBeFocused();
});

for (const { status, message } of [
  { status: 401, message: "Adresa de e-mail sau parola este incorectă." },
  { status: 403, message: "Reîncarcă pagina și încearcă din nou." },
  { status: 422, message: "Verifică adresa de e-mail și parola." },
  { status: 429, message: "Încearcă din nou peste 42 de secunde." },
  { status: 503, message: "Serviciul de autentificare nu este disponibil momentan." },
]) {
  test(`explains a ${status} response and allows a retry`, async ({ page }) => {
    await page.route("**/api/auth/login", (route) =>
      route.fulfill({ status, headers: status === 429 ? { "Retry-After": "42" } : {} }),
    );
    await page.goto("/");
    await page.getByLabel("Adresă de e-mail").fill("demo@example.invalid");
    await page.getByLabel("Parolă").fill("browser-test-only");
    const submit = page.getByRole("button", { name: "Intră în cont" });
    await submit.click();
    await expect(page.getByRole("alert")).toContainText(message);
    await expect(submit).toBeEnabled();
  });
}

test("shows a recoverable error when the network fails", async ({ page }) => {
  await page.route("**/api/auth/login", (route) => route.abort());
  await page.goto("/");
  await page.getByLabel("Adresă de e-mail").fill("demo@example.invalid");
  await page.getByLabel("Parolă").fill("browser-test-only");
  await page.getByRole("button", { name: "Intră în cont" }).click();
  await expect(page.getByRole("alert")).toContainText("Serviciul de autentificare nu este disponibil momentan.");
});

for (const [width, height] of [[360, 800], [1440, 900]]) {
  test(`renders the mock layout at ${width}×${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.goto("/");
    await expect(page.getByRole("button", { name: "Intră în cont" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    if (process.env.P41_SCREENSHOT_DIR) {
      await page.screenshot({ path: `${process.env.P41_SCREENSHOT_DIR}/DS-p41-login.${width}x${height}.light.png` });
    }
  });
}
