import { expect, test } from "@playwright/test";
import { randomUUID } from "node:crypto";

test("admin creates an account and confirms issuing a replacement password", async ({ page }) => {
  const secret = randomUUID();
  const account = { id: 21, name: "Student demo", email: "pilot@example.invalid", role: "student" };
  const received = { temporary_password: secret, temporary_password_expires_at: "2030-01-19T10:00:00Z" };
  await page.route("**/api/auth/me", route => route.fulfill({ json: { role: "admin" } }));
  await page.route("**/api/account", route => route.fulfill({ json: { name: "Administrator demo", role: "admin" } }));
  let created = false;
  await page.route("**/api/admin/accounts", route => {
    if (route.request().method() === "GET") return route.fulfill({ json: created ? [account] : [] });
    expect(route.request().postDataJSON()).toEqual({ name: account.name, email: account.email, role: account.role });
    created = true;
    return route.fulfill({ status: 201, json: { ...account, ...received } });
  });
  await page.route("**/api/admin/accounts/21/temporary-password", route => {
    return route.fulfill({ json: { ...account, ...received } });
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Conturi", exact: true })).toBeVisible();
  await page.getByLabel("Numele și prenumele").fill(account.name);
  await page.getByLabel("Adresă de e-mail").fill(account.email);
  await page.getByLabel("Rol").selectOption("student");
  await page.getByRole("button", { name: "Creează contul" }).click();
  await expect(page.getByLabel("Parolă temporară")).toHaveValue(secret);
  await page.getByRole("button", { name: "Ascunde parola" }).click();
  await page.getByRole("button", { name: "Emite o parolă temporară" }).click();
  await expect(page.getByText("Sesiunile active ale contului se vor închide.")).toBeVisible();
  await page.getByRole("button", { name: "Confirmă emiterea" }).click();
  await expect(page.getByLabel("Parolă temporară")).toHaveValue(secret);
});

test("a temporary password must be replaced before entering the student portal", async ({ page }) => {
  const temporary = randomUUID();
  const permanent = randomUUID();
  await page.route("**/api/auth/me", route => route.fulfill({ status: 401 }));
  await page.route("**/api/auth/login", route => route.fulfill({ status: 409, json: { detail: "password_change_required" } }));
  await page.route("**/api/auth/change-temporary-password", route => {
    expect(route.request().postDataJSON()).toEqual({
      email: "pilot@example.invalid", temporary_password: temporary, new_password: permanent,
    });
    return route.fulfill({ json: { role: "student" } });
  });
  await page.route("**/api/account", route => route.fulfill({ json: { name: "Student demo", role: "student" } }));
  await page.route("**/api/student/requests", route => route.fulfill({ json: [] }));
  await page.goto("/");
  await page.getByLabel("Adresă de e-mail").fill("pilot@example.invalid");
  await page.getByLabel("Parolă", { exact: true }).fill(temporary);
  await page.getByRole("button", { name: "Intră în cont" }).click();
  await expect(page.getByRole("heading", { name: "Schimbă parola temporară" })).toBeVisible();
  await page.getByLabel("Parolă nouă", { exact: true }).fill(permanent);
  await page.getByLabel("Confirmă parola nouă").fill(permanent);
  await page.getByRole("button", { name: "Schimbă parola și intră în cont" }).click();
  await expect(page.getByRole("heading", { name: "Cererile mele" })).toBeVisible();
});

for (const [width, height] of [[360, 800], [1440, 900]]) {
  test(`renders pilot accounts at ${width}×${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.route("**/api/auth/me", route => route.fulfill({ json: { role: "admin" } }));
    await page.route("**/api/account", route => route.fulfill({ json: { name: "Administrator demo", role: "admin" } }));
    await page.route("**/api/admin/accounts", route => route.fulfill({ json: [
      { id: 21, name: "Student demo", email: "pilot@example.invalid", role: "student" },
    ] }));
    await page.goto("/");
    await expect(page.getByText("pilot@example.invalid")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    if (process.env.P41_SCREENSHOT_DIR) {
      await page.screenshot({ path: `${process.env.P41_SCREENSHOT_DIR}/DS-p41-pilot-accounts.${width}x${height}.light.png`, fullPage: true });
    }
  });

  test(`renders first-login password change at ${width}×${height}`, async ({ page }) => {
    await page.setViewportSize({ width, height });
    await page.route("**/api/auth/me", route => route.fulfill({ status: 401 }));
    await page.route("**/api/auth/login", route => route.fulfill({ status: 409, json: { detail: "password_change_required" } }));
    await page.goto("/");
    await page.getByLabel("Adresă de e-mail").fill("pilot@example.invalid");
    await page.getByLabel("Parolă", { exact: true }).fill(randomUUID());
    await page.getByRole("button", { name: "Intră în cont" }).click();
    await expect(page.getByRole("heading", { name: "Schimbă parola temporară" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    if (process.env.P41_SCREENSHOT_DIR) {
      await page.screenshot({ path: `${process.env.P41_SCREENSHOT_DIR}/DS-p41-change-temporary-password.${width}x${height}.light.png` });
    }
  });
}
