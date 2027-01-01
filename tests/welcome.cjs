// Against a fresh instance started with ./start, using real local inference.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport: {width: 1440, height: 900}});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.goto("http://127.0.0.1:" + Number(process.env.WEB_PORT || 8765));
    await page.waitForSelector("#status.online");
    if (process.env.REPEAT_SAMPLE === "1") {
      await page.waitForSelector(".evidence");
      await page.click("#clear");
      await page.waitForSelector(".evidence", {state:"detached"});
    }
    await page.getByText("试试跨文档问答", {exact:true}).waitFor({timeout:60000});
    assert.equal(await page.locator(".node").count(), 3);
    assert.equal(await page.locator("#sources .file").count(), 2);
    const question = "星澜号停靠的码头位于哪个港区？";
    await page.getByText(question, {exact:true}).click();
    assert.equal(await page.inputValue("#query"), question);
    if (process.env.SHOTS) await page.screenshot({path:process.env.SHOTS + "/welcome.png"});
    await page.click("#send");
    await page.waitForFunction(() => document.querySelector(".evidence") ||
      document.querySelector("#phase").textContent.includes("失败"), null, {timeout:600000});
    const messages = await page.innerText("#messages");
    console.log(messages);
    assert.match(messages.split("检索来源")[0], /芦湾港区/);
    for (const name of ["arrival.md", "harbor.md", "青石码头"]) assert.ok(messages.includes(name));
    assert.deepEqual(errors, []);
    if (process.env.SHOTS) await page.screenshot({path:process.env.SHOTS + "/result.png"});
  } finally {
    await browser.close();
  }
})().catch(e => {console.error(e); process.exitCode=1});
