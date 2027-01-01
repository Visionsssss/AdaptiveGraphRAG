// Run against a disposable instance immediately after warmup.
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
(async()=>{
  const expected=process.env.EXPECT_DEVICE;
  assert.ok(["cpu","gpu"].includes(expected));
  const browser=await chromium.launch();
  try{
    const page=await browser.newPage();
    await page.goto("http://127.0.0.1:"+Number(process.env.WEB_PORT||8765));
    await page.waitForSelector("#status.online");
    await page.click("#settings");
    await page.waitForFunction(()=>document.querySelector("#residency").textContent.startsWith("对话："));
    const report=await page.innerText("#residency");
    console.log(report);
    assert.ok(report.startsWith("对话："+expected.toUpperCase()));
    if(process.env.SHOTS)await page.screenshot({path:process.env.SHOTS+"/device.png"});
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
