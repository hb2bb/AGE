// Run against a disposable local fixture, never against a user's active workspace.
const {chromium}=require('playwright-core');
const {strict:assert}=require('assert');

async function checkTouchTarget(page,selector,protectedTarget){
  const style=await page.locator(selector).first().evaluate(node=>{
    const css=getComputedStyle(node);
    const menu=pointerType=>node.dispatchEvent(new PointerEvent("contextmenu",
      {pointerType,bubbles:true,cancelable:true}));
    return [css.webkitTapHighlightColor,css.userSelect,css.touchAction,menu("touch"),menu("mouse")];
  });
  assert.equal(style[0],"rgba(0, 0, 0, 0)",selector);
  assert.equal(style[1]==="none",protectedTarget,selector);
  assert.equal(style[2]==="none",selector==="canvas"||selector==="#publicGame"||selector==="#game",selector);
  assert.equal(style[3],!protectedTarget,selector);
  assert.equal(style[4],true,selector);
}

async function holdAndDrag(page,selector){
  await checkTouchTarget(page,selector,true);
  const target=page.locator(selector);
  await target.scrollIntoViewIfNeeded();
  const events=await target.evaluateHandle(canvas=>{
    const trace=[];
    for(const type of ["pointerdown","pointermove","pointerup","pointercancel"]){
      canvas.addEventListener(type,e=>{if(e.pointerType==="touch")trace.push(type)});
    }
    return trace;
  });
  const r=await target.boundingBox(),point={x:r.x+r.width/2,y:r.y+r.height/2};
  const session=await page.context().newCDPSession(page);
  const send=(type,touchPoints)=>session.send("Input.dispatchTouchEvent",{type,touchPoints});
  await send("touchStart",[point]);
  await page.waitForTimeout(850);
  await send("touchMove",[{x:point.x+32,y:point.y-18}]);
  await send("touchEnd",[]);
  await session.detach();
  const recorded=await events.jsonValue();
  await events.dispose();
  assert.deepEqual([...new Set(recorded)],["pointerdown","pointermove","pointerup"]);
}

(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.AGE_BROWSER||undefined});
  try{
    const context=await browser.newContext({viewport:{width:1440,height:900}});
    const page=await context.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.setDefaultTimeout(20000);
    const origin=process.argv[2];
    assert.match(origin,/^http:\/\/127\.0\.0\.1:\d+$/);
    await page.goto(origin);
    const idle=()=>page.locator('#send:enabled').waitFor();
    const go=async button=>{await page.click(button);await idle()};
    const msg=async text=>{
      await page.fill('#message',text);
      await go('#send');
    };
    await page.waitForSelector('#cards .hallCard canvas[data-kind="cover"]');
    assert.equal(await page.isVisible('main'),false);
    assert.equal(await page.locator('#monitor,#stats,#transcripts,#turnCode').count(),0);
    assert.equal(await page.innerText('#new'),'创作游戏');
    assert.equal(await page.locator('#cards .hallCard').count(),1);
    await page.click('#library');
    await page.locator('#list button').filter({hasText:'星河糖坊'}).click();
    await idle();
    assert.equal(await page.isVisible('#monitor'),false);
    assert.equal(await page.locator('#name').textContent(),'星河糖坊');
    assert.equal(await page.locator('#connection,#notice,.compose .foot').count(),0);
    assert.equal(await page.isVisible('#ai'),false);
    await page.click('#more');
    await page.click('#privacyInfo');
    assert.match(await page.innerText('#privacyText'),/管理员可查看/);
    await page.click('#privacyClose');
    await page.click('#hall');
    await page.goto(origin+'/#ai');
    await page.waitForSelector('#ai');
    assert.equal(await page.locator('#secret').inputValue(),"");
    await page.selectOption('#provider','deepseek');
    assert.equal(await page.locator('#codeModel option').count(),2);
    await page.selectOption('#provider','openai');
    assert.equal(await page.locator('#openaiFields').isVisible(),true);
    assert.equal(await page.locator('#codexModel').isVisible(),false);
    assert.equal(await page.locator('#secret').inputValue(),"");
    await page.selectOption('#provider','codex_api');
    assert.equal(await page.locator('#codexModel').isVisible(),true);
    assert.equal(await page.locator('#dsFields').isVisible(),false);
    assert.equal(await page.locator('#secret').inputValue(),"");
    if(await page.locator('#secret').isEnabled())await page.fill('#secret','fake-offline-only');
    await page.selectOption('#provider','codex');
    assert.equal(await page.locator('#secret').inputValue(),"");
    assert.equal(await page.locator('#reserve').isVisible(),true);
    assert.equal(await page.innerText('#testKey'),'查询额度');
    await page.click('#aiClose');
    await page.click('#new');
    await idle();
    assert.equal(await page.isVisible('#monitor'),false);
    assert.equal(await page.innerText('#name'),'新创意');
    await msg('无关话题测试');
    assert.match(await page.innerText('#log'),/这里只讨论游戏创作/);
    await msg('我想做一个回声游戏');
    await msg('不限时间');
    assert.doesNotMatch(await page.innerText('aside'),/本地工具|tokens|US\$|DeepSeek|Astra|AI 设置|Shift \+ Enter/);
    await page.click('#planTab');
    assert.match(await page.innerText('#plan'),/不限时间/);
    await page.reload();
    await page.getByRole('button',{name:'生成游戏'}).waitFor();
    await go('#apply');
    await page.waitForSelector('#cover',{state:'hidden'});
    assert.equal(await page.innerText('#name'),'回声环');
    await page.click('#game');
    await page.waitForTimeout(180);
    assert.equal(await page.evaluate(()=>player.summary.pulse),3);
    await page.click('#hall');
    await page.locator('#cards button').filter({hasText:'回声环'}).click();
    await page.waitForSelector('#publicCover',{state:'hidden'});
    await page.click('#publicGame');
    await page.waitForTimeout(180);
    assert.equal(await page.locator('#viewOrigin').count(),0);
    await page.click('#backHall');
    await page.click('#leaveHall');
    assert.equal(await page.innerText('#name'),'回声环');
    assert.equal(await page.evaluate(()=>player.summary.pulse),3);
    await msg('改名');
    assert.equal(await page.innerText('#name'),'声波港');
    await page.reload();
    await page.locator('#draftMark').waitFor();
    assert.equal(await page.innerText('#name'),'声波港');
    await go('#save');
    await page.locator('#draftMark').waitFor({state:'hidden'});
    await page.click('#hall');
    await page.click('#journal');
    await page.locator('#cards button').filter({hasText:'回声环'}).waitFor();
    assert.equal(await page.locator('#cards button').count(),3);
    await page.locator('#cards button').filter({hasText:'回声环'}).click();
    await page.waitForSelector('#publicCover',{state:'hidden'});
    assert.equal(await page.innerText('#playTitle'),'回声环');
    await page.click('#backHall');
    await page.click('#leaveHall');
    const mobile={viewport:{width:375,height:780},isMobile:true,hasTouch:true};
    const other=await browser.newPage(mobile);
    await other.goto(origin);
    await other.waitForSelector('#cards .hallCard');
    assert.equal(await other.locator('#connection,#notice,.compose .foot').count(),0);
    assert.equal(await other.isVisible('#monitor'),false);
    const forbidden=await other.evaluate(async()=> (await fetch('/api',{method:'POST',
      headers:{'Content-Type':'application/json','X-Age':'studio'},
      body:JSON.stringify({op:'monitor',admin:true,uid:1})})).status);
    assert.equal(forbidden,403);
    for(const op of ['conversations','conversation','turnSource']){
      const code=await other.evaluate(async op=>(await fetch('/api',{method:'POST',
        headers:{'Content-Type':'application/json','X-Age':'studio'},
        body:JSON.stringify({op,id:1,uid:1,admin:true})})).status,op);
      assert.equal(code,403);
    }
    await checkTouchTarget(other,'.hallCard strong',true);
    await checkTouchTarget(other,'#findGame',false);
    await other.fill('#findGame','声波港');
    await other.locator('#cards button').filter({hasText:'声波港'}).click();
    await other.waitForSelector('#publicCover',{state:'hidden'});
    assert.equal(await other.innerText('#playTitle'),'声波港');
    await holdAndDrag(other,'#publicGame');
    assert.equal(await other.isVisible('#viewOrigin'),false);
    await other.click('#backHall');
    await other.click('#journal');
    await other.waitForSelector('#cards .empty');
    await other.click('#new');
    await checkTouchTarget(other,'#message',false);
    await checkTouchTarget(other,'#game',true);
    await other.fill('#message','保留文字选择');
    assert.equal(await other.locator('#message').evaluate(input=>{
      input.select();return input.selectionEnd-input.selectionStart;
    }),6);
    // A stale server may still send a raw worker failure after polling.
    await other.route('**/api',route=>{
      const {op}=route.request().postDataJSON();
      if(op==='generate')return route.fulfill({json:{id:"fixture"}});
      if(op==='poll')return route.fulfill({json:{done:true,error:"试玩中断 _quickjs.JSException: SyntaxError: unexpected token in expression: '}'"}});
      return route.continue();
    });
    await other.fill('#message','做一个靠回声探索遗迹的游戏');
    await other.click('#apply');
    await other.locator('#toast').filter({hasText:'原有内容已保留'}).waitFor();
    assert.doesNotMatch(await other.innerText('body'),/SyntaxError|JSException|试玩中断|本地提示/);
    assert.equal(await other.inputValue('#message'),'做一个靠回声探索遗迹的游戏');
    assert.equal(await other.isEnabled('#apply'),true);
    await other.unroute('**/api');
    assert.equal((await other.goto(origin+'/admin')).status(),403);
    await other.close();
    await page.click('#hall');
    const dashboard=await page.context().newPage();
    dashboard.on('pageerror',e=>errors.push(e.message));
    assert.equal((await dashboard.goto(origin+'/admin')).status(),200);
    assert.equal(await dashboard.locator('#arcade,#game,#message,#new').count(),0);
    await dashboard.waitForSelector('#stats #trend svg');
    assert.deepEqual(await dashboard.locator('#statCards strong').allTextContents(),['2','5','1','3']);
    await dashboard.click('#openTranscripts');
    await dashboard.waitForSelector('#threadLog .archiveTurn');
    assert.equal(await dashboard.locator('#threadLog .archiveTurn').count(),6);
    assert.match(await dashboard.innerText('#threadLog'),/无关话题测试/);
    assert.match(await dashboard.innerText('#threadLog'),/我想做一个回声游戏/);
    assert.match(await dashboard.innerText('#threadLog'),/改名/);
    await dashboard.locator('#threadLog .archiveTurn').filter({hasText:'修改游戏'}).getByText('查看源码').click();
    await dashboard.waitForSelector('#fileChoice option',{state:'attached'});
    await dashboard.selectOption('#fileChoice','simulation.js');
    assert.match(await dashboard.innerText('#fileBody'),/function init/);
    await dashboard.getByRole('button',{name:'本轮差异'}).click();
    await dashboard.selectOption('#fileChoice','cover.js');
    assert.match(await dashboard.innerText('#fileBody'),/#ff8256/);
    await dashboard.selectOption('#fileChoice','game.json');
    assert.match(await dashboard.innerText('#fileBody'),/声波港/);
    assert.match(await dashboard.innerText('#fileBody'),/回声环/);
    if(process.env.AGE_STATS_SCREENSHOTS)await dashboard.screenshot({path:'build/turn-test.png'});
    await dashboard.click('#closeCode');
    if(process.env.AGE_STATS_SCREENSHOTS){
      await dashboard.screenshot({path:'build/chat-test.png'});
      await dashboard.setViewportSize({width:375,height:800});
      await dashboard.screenshot({path:'build/chat-mobile.png'});
      await dashboard.setViewportSize({width:1440,height:900});
    }
    await dashboard.click('#closeChats');
    await dashboard.click('[data-list="jobs"]');
    assert.equal(await dashboard.locator('#statTable tbody tr').count(),3);
    await dashboard.click('[data-list="users"]');
    assert.equal(await dashboard.locator('#statTable tbody tr').count(),2);
    await dashboard.click('[data-list="games"]');
    assert.match(await dashboard.innerText('#statTable'),/声波港/);
    await dashboard.click('[data-list="recent"]');
    if(process.env.AGE_STATS_SCREENSHOTS){
      await dashboard.screenshot({path:"build/monitor-test.png"});
      await dashboard.setViewportSize({width:375,height:800});
      await dashboard.screenshot({path:"build/monitor-mobile.png"});
      await dashboard.setViewportSize({width:1440,height:900});
    }
    await dashboard.check('#excludeOwner');
    await dashboard.waitForSelector('#statsExport:enabled');
    assert.deepEqual(await dashboard.locator('#statCards strong').allTextContents(),['1','0','0','1']);
    await dashboard.click('[data-days="30"]');
    await dashboard.waitForSelector('#statsExport:enabled');
    const csvPromise=dashboard.waitForEvent('download');
    await dashboard.click('#statsExport');
    const csv=require("fs").readFileSync(await (await csvPromise).path(),"utf8");
    assert.equal(csv.split(/\r?\n/).length,31);
    assert.ok(csv.includes("访客人数")&&!csv.includes("无关话题测试"));
    await dashboard.click('[data-list="games"]');
    await dashboard.locator('#statTable .viewOrigin').click();
    await dashboard.waitForSelector('#threadLog .linkedTurn');
    assert.match(await dashboard.innerText('#threadLog .linkedTurn'),/保存游戏/);
    await dashboard.close();
    await page.bringToFront();
    await page.click('#library');
    await page.locator('#list button').filter({hasText:'声波港'}).click();
    await idle();
    await page.click('#more');
    await go('#test');
    assert.match(await page.innerText('#log'),/本地试玩 · 无渲染/);
    await page.click('#more');
    await go('#visualTest');
    assert.match(await page.innerText('#log'),/状态、时间和事件一致/);
    await page.click('#more');
    const download=page.waitForEvent("download");
    await page.click('#export');
    const file=await download;
    const standalone=await browser.newPage(mobile);
    await standalone.context().setOffline(true);
    const dest=require("path").resolve("build/test-offline.html");
    await file.saveAs(dest);
    await standalone.goto(require('url').pathToFileURL(dest).href);
    await standalone.waitForTimeout(650);
    assert.equal(await standalone.evaluate(()=>p.ready),true);
    await holdAndDrag(standalone,'canvas');
    await standalone.waitForTimeout(200);
    assert.equal(await standalone.evaluate(()=>p.summary.pulse),3);
    assert.deepEqual(errors,[]);
    console.log('PASS browser topic rejection, generation, draft restore, edit, hall, private journal, mobile guest, admin analytics, private transcripts, version diff, CSV, review, offline HTML');
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
