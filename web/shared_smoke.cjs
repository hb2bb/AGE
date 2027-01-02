// Only run via the disposable, loopback-only fixture in tools/test_web.py.
const {chromium}=require("playwright-core");
const {strict:assert}=require("assert");
(async()=>{
  const origin=process.argv[2];
  assert.match(origin,/^http:\/\/127\.0\.0\.1:\d+$/);
  const browser=await chromium.launch({headless:true,executablePath:process.env.AGE_BROWSER||undefined});
  const errors=[];
  async function login(user){
    const p=await browser.newPage({extraHTTPHeaders:{"X-AGE-User":user,"X-AGE-Proxy":"a".repeat(64)}});
    p.on("pageerror",err=>errors.push(err.message));
    await p.goto(origin);
    await p.waitForSelector("#new:enabled");
    assert.equal(await p.locator("#notice,#connection,.compose .foot").count(),0);
    assert.match(await p.textContent("#privacyText"),/服务器按账号/);
    assert.ok(!await p.isVisible("#ai"));
    assert.equal(await p.isVisible("#monitor"),user==="operator");
    return p;
  }
  try{
    const alice=await login("alice"),bob=await login("bob");
    await alice.click("#new");
    assert.ok(!await alice.isVisible("#monitor"));
    await bob.waitForSelector("#cards .empty");
    await alice.fill("#message","我想做一个回声游戏");
    await alice.click("#send");
    await alice.getByRole("button",{name:"生成游戏"}).waitFor();
    await alice.click("#apply");
    await alice.waitForSelector("#draftMark");
    assert.doesNotMatch(await alice.innerText("aside"),/本地工具|tokens|US\$|DeepSeek|Astra|AI 设置|Shift \+ Enter/);
    await bob.bringToFront();
    const card=bob.locator("#cards .hallCard").filter({hasText:"回声环"});
    await card.waitFor({timeout:20000});
    assert.doesNotMatch(await card.innerText(),/alice/);
    await card.click();
    await bob.waitForSelector("#publicCover",{state:"hidden"});
    assert.ok(!await bob.isVisible("#viewOrigin"));
    const owner=await login("operator");
    await owner.click("#new");
    assert.ok(!await owner.isVisible("#monitor"));
    await owner.click("#hall");
    await owner.locator("#cards .hallCard").filter({hasText:"alice"}).click();
    await owner.click("#viewOrigin");
    await owner.waitForSelector(".linkedTurn");
    assert.match(await owner.innerText("#threadLog"),/我想做一个回声游戏/);
    await owner.locator(".linkedTurn button").click();
    await owner.waitForSelector("#fileChoice option",{state:"attached"});
    await owner.selectOption("#fileChoice","simulation.js");
    assert.match(await owner.innerText("#fileBody"),/function init/);
    assert.deepEqual(errors,[]);
    console.log("PASS shared web, idle hall sync, player, owner account, thread and source");
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
