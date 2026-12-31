// Run against a disposable local instance only.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async()=>{
  const browser=await chromium.launch();
  try {
    const page=await browser.newPage({viewport:{width:1440,height:900}});
    const errors=[], stages=new Set();
    page.on("pageerror",e=>{errors.push(e.message);console.error(e)});
    page.on("response",async res=>{
      if(res.url().endsWith("/state")){
        const state=await res.json().catch(()=>null);
        if(state?.job.stage&&!stages.has(state.job.stage)){
          stages.add(state.job.stage);console.log(state.job.stage);
        }
      }
    });
    const url="http://127.0.0.1:"+Number(process.env.WEB_PORT||8765);
    const shot=name=>process.env.SHOTS?page.screenshot({path:process.env.SHOTS+"/"+name+".png"}):null;
    const click=id=>page.locator("#"+id).click();
    await page.goto(url);await page.waitForSelector("#status.online");
    await page.waitForSelector("#create:enabled");
    const key="sail"+Date.now().toString(36);
    await shot("initial");
    await click("settings");await page.selectOption("#hops","3");await page.click("#modelForm .primary");
    await page.waitForSelector("#model",{state:"hidden"});await page.reload();await page.waitForSelector("#status.online");
    await click("settings");assert.equal(await page.inputValue("#hops"),"3");await page.click("#model .close");
    await click("create");await page.fill("#key",key);
    await page.setInputFiles("#files",[
      ["registration.md","# 报名登记\n\n银帆队参加松林杯帆船赛。"],
      ["organizer.md","# 赛事公告\n\n湖滨体育中心主办松林杯帆船赛。"]
    ].map(([name,text])=>({name,mimeType:"text/markdown",buffer:Buffer.from(text)})));
    await click("start");await page.waitForSelector("#build");console.log(key);
    const wait=async()=>{
      // A prior job may still be visible until the new upload returns its job ID.
      await page.waitForFunction(expected=>{
        const phase=document.querySelector("#phase").textContent;
        return phase.startsWith(expected+"\n") && /已完成|任务失败/.test(phase);
      },key,{timeout:900000});
      console.log(await page.innerText("#build"));assert.match(await page.innerText("#phase"),/已完成/);};
    await wait();
    await page.waitForSelector(".node");await shot("graph");
    await page.locator(".node").first().click();await page.waitForSelector("#detail");
    await click("plus");await click("fit");await click("list");
    const rows=await page.innerText("#rows");console.log(rows);
    for(const part of ["银帆队","湖滨体育中心","registration.md","organizer.md"])assert.ok(rows.includes(part));
    await page.click("#relations .close");
    await page.fill("#query","银帆队参加的比赛由哪个机构主办？");await click("send");
    await page.waitForSelector(".mine");
    await page.reload();await page.waitForSelector(".mine",{timeout:90000});await wait();await page.waitForSelector(".evidence");
    const answer=await page.innerText("#messages");console.log(answer);await shot("answer");
    assert.match(answer.split("检索来源")[0],/湖滨体育中心/);
    for(const name of ["registration.md","organizer.md"])assert.ok(answer.includes(name));
    assert.equal(await page.locator(".node").count(),3);
    assert.equal(await page.locator(".evidence div").count(),4);
    assert.ok(stages.has("extract"));assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
