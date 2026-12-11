import { expect, test } from "@playwright/test";

const roles = { student: "Student", secretary: "Secretariat", approver: "Decan", admin: "Administrator" };

for (const [role, label] of Object.entries(roles)) {
  test(`signs in as ${role}, restores the session, and logs out`, async ({ page }) => {
    const email = role === "admin" ? process.env.ADMIN_EMAIL : `${role}@example.invalid`;
    const password = process.env[`${role.toUpperCase()}_PASSWORD`];
    if (!process.env.P41_TEST_URL || !email || !password) {
      throw new Error("Run against the local Compose URL with the seed settings in the environment.");
    }

    await page.goto("/");
    await page.getByLabel("Adresă de e-mail").fill(email);
    await page.getByLabel("Parolă").fill(password);
    await page.getByRole("button", { name: "Intră în cont" }).click();
    await expect(page.getByRole("status")).toContainText(label);
    await page.reload();
    await expect(page.getByRole("status")).toContainText(label);
    await page.getByRole("button", { name: "Deconectare" }).click();
    await expect(page.getByLabel("Parolă")).toBeVisible();
    expect((await page.request.get("/api/auth/me")).status()).toBe(401);
  });
}
