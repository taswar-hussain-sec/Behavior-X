import { test, expect } from "@playwright/test";
test("local research workflow", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.name));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.type());
  });
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true });
  const link = (name: string) => page.getByRole("link", { name, exact: true });
  const fit = async () =>
    expect
      .poll(() =>
        page.evaluate(() => document.documentElement.scrollWidth - innerWidth),
      )
      .toBe(0);
  const portrait = async (name: string) => {
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(230);
    for (const width of [1440, 1280, 1024, 768, 390, 1440]) {
      await page.setViewportSize({ width, height: 1024 });
      await fit();
      if (process.env.BX_LAYOUT && [390, 1024].includes(width))
        await page.screenshot({
          path: test.info().outputPath("lab-" + name + width + ".png"),
          animations: "disabled",
        });
    }
    await page.waitForTimeout(100);
    await fit();
    if (process.env.BX_LAYOUT)
      await page.screenshot({
        path: test.info().outputPath("bx-" + name + ".png"),
        animations: "disabled",
      });
    if (process.env.BX_PORTFOLIO && ["setup", "lab", "accepted", "rejected", "analytics", "history", "populated", "research"].includes(name)) {
      if (name !== "lab") await page.waitForTimeout(900);
      await page.screenshot({
        path: test.info().outputPath(name + ".png"),
        animations: "disabled",
        fullPage: name !== "lab",
      });
    }
  };
  await page.route("**/api/**", (route) =>
    new URL(route.request().url()).origin === "http://127.0.0.1:8019"
      ? route.continue()
      : route.abort(),
  );
  await page.goto("/");
  await expect(button("Connect to workspace")).toBeEnabled();
  await portrait("access");
  await page
    .getByLabel("Operator key", { exact: true })
    .fill(process.env.BX_FIXTURE_KEY!);
  await button("Connect to workspace").click();
  await expect(link("Enroll first profile")).toBeVisible();
  await portrait("overview");
  const operator = page.locator(".session summary");
  await operator.click();
  const settings = page.locator(".session");
  await expect(settings).toContainText("Security mode");
  for (const mode of ["Balanced", "Security"]) {
    await settings.locator("input").fill(process.env.BX_FIXTURE_KEY!);
    await button("Switch to " + mode).click();
    await expect(settings).toContainText(mode + " mode");
    await expect(settings.locator("input")).toHaveValue("");
  }
  await operator.click();
  await link("Enroll first profile").click();
  await page.getByPlaceholder("Enter a pseudonym").fill("Tester");
  const consent = page.getByRole("checkbox");
  await expect(button("Begin enrollment")).toBeDisabled();
  await portrait("setup");
  await consent.check();
  await button("Begin enrollment").click();
  const field = page.getByRole("textbox", { name: "Typing challenge" });
  await expect(field).toBeFocused();
  await expect(page.locator(".plot i")).toHaveCount(0);
  await page.keyboard.down("s");
  await expect(page.locator(".keyboard .lit")).toHaveText("S");
  await page.keyboard.up("s");
  await expect(page.locator(".plot i")).toHaveCount(1);
  await field.blur();
  await expect(page.getByText(/Attempt interrupted/)).toBeVisible();
  await button("Restart attempt").click();
  await expect(field).toBeFocused();
  await field.dispatchEvent("paste");
  await expect(page.getByText(/Attempt interrupted/)).toBeVisible();
  await button("Restart attempt").click();
  async function type() {
    await expect(field).toBeFocused();
    const sentence = (await field.textContent())!;
    await page.keyboard.type(sentence, { delay: 6 });
  }
  for (let i = 1; i <= 5; i++) {
    if (i === 3) {
      await expect(field).toBeFocused();
      const sentence = (await field.textContent())!;
      const split = Math.min(12, sentence.length - 2);
      await page.keyboard.type(sentence.slice(0, split), { delay: 64 });
      await expect(page.locator(".plot i")).toHaveCount(split);
      await portrait("lab");
      await page.keyboard.type(sentence.slice(split), { delay: 6 });
    } else await type();
    await expect(page.getByText(i + "/5 confirmed")).toBeVisible();
    await button(i === 5 ? "Save profile" : "Next sentence").click();
  }
  await link("Verify profile").click();
  await consent.check();
  await button("Start verification").click();
  const response = page.waitForResponse(
    (r) => r.url().endsWith("/api/verify") && r.request().method() === "POST",
  );
  await expect(field).toBeFocused();
  await portrait("verify");
  await type();
  const result = await response;
  expect(result.ok()).toBeTruthy();
  expect(Object.keys(result.request().postDataJSON()).sort()).toEqual([
    "challenge_id",
    "interrupted",
    "press",
    "profile_id",
    "release",
    "text_matches",
    "unit",
  ]);
  const { accepted, score, threshold, policy, policy_version } =
    await result.json();
  expect(policy).toBe("security");
  expect(policy_version).toBe("v1");
  expect(accepted).toBe(score >= threshold);
  await expect(page.locator(".gauge path[transform]")).toHaveAttribute(
    "transform",
    "rotate(" + (180 * threshold - 90) + " 130 130)",
  );
  await expect(page.locator(".result")).toContainText(
    "Required threshold " + threshold.toFixed(4),
  );
  await expect(
    page.getByText(accepted ? "Behavioral match" : "Behavioral mismatch"),
  ).toBeVisible();
  await expect(
    page.getByText("Score " + score.toFixed(4), { exact: false }),
  ).toBeVisible();
  await fit();
  await portrait("result");
  if (process.env.BX_PORTFOLIO) await portrait(accepted ? "accepted" : "rejected");
  await link("View analytics").click();
  await expect(page.getByText("Median hold")).toBeVisible();
  await expect(page.getByText("Typing speed")).toBeVisible();
  await portrait("analytics");
  await page.locator('nav a[href="/history"]').click();
  await expect(page.locator("tbody tr")).toHaveCount(1);
  await expect(page.locator("tbody")).toContainText(score.toFixed(4));
  await expect(page.locator("tbody")).toContainText("Security v1");
  await expect(page.locator("tbody")).toContainText(threshold.toFixed(4));
  await portrait("history");
  await page
    .getByLabel("Decision", { exact: true })
    .selectOption(String(!accepted));
  await expect(page.getByText("No matching records")).toBeVisible();
  // Exercise a second rhythm with the same real model. Never force the outcome.
  await link("Live Lab").click();
  await page.locator(".switch").getByText("Verify").click();
  await page.getByRole("combobox").selectOption({ index: 1 });
  await consent.check();
  await button("Start verification").click();
  await expect(field).toBeFocused();
  const second = page.waitForResponse(
    (r) => r.url().endsWith("/api/verify") && r.request().method() === "POST",
  );
  await page.keyboard.type((await field.textContent())!, { delay: 145 });
  const probe = await (await second).json();
  await expect(page.locator(".result")).toHaveClass(
    probe.accepted ? /accept/ : /reject/,
  );
  if (!probe.accepted) {
    await expect(page.locator(".result")).toHaveCSS(
      "background-color",
      "rgb(74, 21, 27)",
    );
    await expect(page.locator(".result")).toContainText(
      "Your typing pattern differs from the enrolled behavioral profile.",
    );
  }
  await portrait("second");
  if (process.env.BX_PORTFOLIO) await portrait(probe.accepted ? "accepted" : "rejected");
  await link("Overview").click();
  await expect(page.getByText("Decision distribution")).toBeVisible();
  await expect(page.locator(".recharts-bar-rectangle").first()).toBeVisible();
  await portrait("populated");
  await page.setViewportSize({ width: 820, height: 1000 });
  await fit();
  await page.setViewportSize({ width: 375, height: 812 });
  await fit();
  await button("Open navigation").click();
  await link("Research").click();
  await expect(page.locator("main img")).toHaveCount(4);
  await page.locator("main img").evaluateAll((images) =>
    Promise.all(
      images.map((img) => {
        const el = img as HTMLImageElement;
        el.loading = "eager";
        return el.decode();
      }),
    ),
  );
  await expect(page.getByText("Operating thresholds")).toBeVisible();
  await expect(page.locator("main")).toContainText(String(threshold));
  await portrait("research");
  await page.setViewportSize({ width: 390, height: 844 });
  await button("Open navigation").click();
  await link("Profiles").click();
  await expect(button("Delete Tester")).toBeVisible();
  await portrait("profiles");
  page.once("dialog", (dialog) => dialog.accept());
  await button("Delete Tester").click();
  await expect(button("Delete Tester")).toHaveCount(0);
  await page.locator(".session summary").click();
  await button("End session").click();
  await expect(button("Connect to workspace")).toBeEnabled();
  expect(errors).toEqual([]);
});
