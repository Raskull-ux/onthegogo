import asyncio, json, os, sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL='file://'+os.path.join(ROOT,'index.html')
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        ctx = await b.new_context(viewport={'width':390,'height':844}, device_scale_factor=2)
        pg = await ctx.new_page(); errs=[]; r={}
        pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: asyncio.ensure_future(d.accept('Paper City')))
        await pg.goto(URL); await pg.wait_for_timeout(1800)
        r['driver_welcome']= 'What do you drive for?' in await pg.inner_text('#app')
        await pg.evaluate("applyTpl('job')"); await pg.click('text=Start'); await pg.click('nav >> text=Today')
        r['mode_paycheck']= await pg.evaluate("S.mode==='paycheck' && S.taxPct===0")
        await pg.click('.schip >> nth=0')
        await pg.fill('#inAmt','1200'); await pg.click('.btn:has-text("Add")')
        a=await pg.evaluate("(()=>{const d=computeAll().byDay[todayKey()];return Object.fromEntries(S.piles.map(p=>[p.name,Math.round(d.alloc[p.id])]))})()")
        r['paycheck_split']=a
        r['rent_900_bills_300']= a['Rent or mortgage']==900 and a['Bills']==300
        txt=await pg.inner_text('#app')
        r['no_build_number']= 'BUILD' not in txt.upper()
        r['no_yours']= 'yours' not in txt.lower()
        r['no_tag_or_debt_in_moneyout']= 'tag' not in txt.lower() and 'debt' not in txt.lower()
        r['spending_money_row']= 'SPENDING MONEY' in txt.upper()
        r['still_needed']= 'still needed this month' in txt
        # tap today's entry to edit
        await pg.click('.chip:has-text("✎")')
        r['tap_goes_to_log_edit']= await pg.evaluate("tab==='history' && editing!==null") and await pg.locator('#edAmt').count()==1
        await pg.fill('#edAmt','1250'); await pg.click('text=Save'); 
        r['edit_saved']= await pg.evaluate("S.income[0].amount===1250")
        # add a job source
        await pg.click('nav >> text=Today'); await pg.click('text=+ New')
        r['source_added']= await pg.evaluate("S.sources.includes('Paper City')")
        # plan: Friday, check items, edit
        await pg.click('nav >> text=Plan'); await pg.click('.daychips .chip >> nth=5')
        await pg.click('.blk >> nth=0'); await pg.click('.blk >> nth=1')
        r['friday_checkable']= await pg.evaluate("(S.checks[addDays(weekStart(todayKey()),5)]||[]).length===2")
        await pg.click('text=Edit'); 
        r['friday_edit_rows']= await pg.locator('.planrow').count()>5
        await pg.fill('.planrow input >> nth=1','Gym'); await pg.press('.planrow input >> nth=1','Tab')
        await pg.click('text=Done')
        r['friday_still_there']= await pg.locator('.blk').count()>5 and 'Gym' in await pg.inner_text('#app')
        await pg.click('.daychips .chip >> nth=4'); r['thursday_ok']= await pg.locator('.blk').count()>5
        await pg.click('.daychips .chip >> nth=5'); r['friday_checks_persist']= await pg.locator('.blk.done').count()==2
        # setup: tax toggle & state
        await pg.click('nav >> text=Setup')
        r['setup_has_monthly']= 'PER MONTH' in (await pg.inner_text('#app')).upper()
        await pg.click('text=Set aside for taxes'); await pg.select_option('select >> nth=0','CT') if False else None
        await pg.evaluate("setState('CT')")
        r['ct_17']= await pg.evaluate("S.taxPct===17")
        r['tax_est_text']= 'About 17%' in await pg.inner_text('#app')
        await pg.evaluate("setState('TX')"); r['tx_12']= await pg.evaluate("S.taxPct===12")
        await pg.click('text=No taxes'); r['tax_off']= await pg.evaluate("S.taxPct===0")
        # daily mode switch
        await pg.click('text=Day to day'); r['daily_targets_back']= await pg.evaluate("S.mode==='daily' && S.dayTargets[1]===100")
        # gig daily flow
        await pg.evaluate("localStorage.clear();S=structuredClone(DEFAULTS);tab='setup';render();applyTpl('gig');S.setupDone=true;save();tab='today';render()")
        await pg.fill('#inAmt','200'); await pg.click('.btn:has-text("Add")')
        g=await pg.evaluate("(()=>{const d=computeAll().byDay[todayKey()];return Object.fromEntries(S.piles.map(p=>[p.name,Math.round(d.alloc[p.id]*100)/100]))})()")
        r['gig_daily_split']=g
        r['gig_spending_gets_leftover']= g['Spending money']>100
        # week tab named Totals, month works
        r['nav_totals']= 'TOTALS' in (await pg.inner_text('nav')).upper()
        await pg.screenshot(path='/tmp/g.png')
        await pg.evaluate("tab='setup';render();scrollTo(0,0)"); await pg.wait_for_timeout(100); await pg.screenshot(path='/tmp/setup6.png')
        await pg.evaluate("setLang('es');tab='today';render()")
        for t in ['drive','shop','plan','week','history','setup']: await pg.evaluate(f"tab='{t}';render()")
        # ---- driver features (OnTheGoGo) ----
        await pg.evaluate("setLang('en');tab='today';render()")
        await pg.click('nav >> text=Drive')
        r['drive_tab']= await pg.evaluate("tab==='drive'")
        await pg.fill('#odoIn','152340'); await pg.click('text=Start shift')
        r['shift_started']= await pg.evaluate("!!activeShift() && activeShift().s===152340")
        await pg.evaluate("activeShift().t0=Date.now()-4*3.6e6;save();render()")
        await pg.fill('#odoIn','152300'); await pg.click('text=End shift')
        r['end_below_start_blocked']= await pg.evaluate("!!activeShift()")
        await pg.fill('#odoIn','152420'); await pg.fill('#payIn','200'); await pg.click('text=End shift')
        r['pay_logged_with_shift']= await pg.evaluate("shPay(S.shifts[0])===200 && S.income.some(e=>e.id===S.shifts[0].inc && e.source==='DoorDash')")
        # every number opens an info sheet
        await pg.click('.stats .tap >> nth=0'); r['info_sheet_opens']= await pg.locator('#sheet').count()==1
        await pg.click('#sheet .btn:has-text("Got it")'); r['info_sheet_closes']= await pg.locator('#sheet').count()==0
        await pg.click('.pile.tap:has-text("Gas")'); r['gas_sheet_math']= '30 mpg' in await pg.inner_text('#sheet')
        await pg.click('#sheet .btn:has-text("Car settings")'); r['gas_sheet_opens_car']= await pg.evaluate("document.getElementById('carSet').open")
        # edit a shift
        await pg.click('.entry.tap >> nth=0'); r['shift_editor_opens']= await pg.locator('#esEnd').count()==1
        await pg.fill('#esEnd','152430'); await pg.fill('#esPay','210'); await pg.click('.shed .btn:has-text("Save")')
        r['shift_edit_saved']= await pg.evaluate("shMiles(S.shifts[0])===90 && shPay(S.shifts[0])===210 && S.income.filter(e=>e.id===S.shifts[0].inc).length===1")
        await pg.evaluate("S.shifts[0].e=152420;linkPay(S.shifts[0],200);save();render()")
        r['shift_80mi']= await pg.evaluate("!activeShift() && shMiles(S.shifts[0])===80 && Math.abs(shHours(S.shifts[0])-4)<0.05")
        w=await pg.evaluate("weekDrive()")
        r['week_gas_math']= abs(w['gas']-80/30*3.25)<0.01 and w['miles']==80
        r['real_profit']= abs(w['real']-(w['earned']-w['gas']))<0.01
        # order checker: his rule $1.50/mi out, $1/mi heading home
        await pg.fill('#ocPay','15'); await pg.fill('#ocMi','10')
        r['oc_15_10_take']= 'TAKE IT' in await pg.inner_text('#ocOut')
        await pg.fill('#ocPay','12')
        r['oc_12_10_pass']= 'PASS' in await pg.inner_text('#ocOut')
        await pg.fill('#ocPay','14')
        r['oc_14_10_close']= 'CLOSE CALL' in await pg.inner_text('#ocOut')
        await pg.click('.hsw >> text=Heading home'); await pg.fill('#ocPay','12')
        r['oc_home_12_10_take']= 'TAKE IT' in await pg.inner_text('#ocOut')
        await pg.screenshot(path='/tmp/drive1.png', full_page=True)
        # oil
        await pg.fill('#oilIn','150000'); await pg.click('#oilIn ~ button')
        r['oil_due_text']= 'Oil change in 2,580 mi' in await pg.inner_text('#app')
        # past shift + IRS rate
        await pg.evaluate("S.shifts.push({id:'x1',date:'2026-06-30',s:1000,e:1100,t0:null,t1:null,hrs:3,apps:[]});save()")
        r['irs_split']= await pg.evaluate("irsRate('2026-06-30')===0.725 && irsRate('2026-07-01')===0.76")
        # data separation from GoGo
        r['own_key']= await pg.evaluate("KEY==='otgg1' && !!localStorage.getItem('otgg1')")
        r['fund_hidden_no_link']= 'GPS Fund' not in await pg.inner_text('#app')
        # migration from old shape
        await pg.evaluate("const o=JSON.parse(localStorage.getItem('otgg1'));o.v=3;delete o.shifts;delete o.car;localStorage.setItem('otgg1',JSON.stringify(o));S=load();migrate()")
        r['migrate_v4']= await pg.evaluate("S.v===5 && S.car.irs===0.765 && Array.isArray(S.shifts) && S.car.rate===1.5")
        await pg.evaluate("tab='drive';render()")
        await pg.evaluate("setLang('es');render()"); r['drive_es']= 'Manejo' in await pg.inner_text('nav')
        await pg.evaluate("setLang('en');tab='today';S.shifts.push({id:'a1',date:todayKey(),s:5,e:null,t0:Date.now(),t1:null,hrs:null,apps:[]});save();render()")
        r['today_shift_banner']= 'On shift' in await pg.inner_text('#app')
        # ---- tap anything (Today / Totals / Month / Log) ----
        await pg.evaluate("closeSheet();S.shifts=S.shifts.filter(x=>x.e!=null);save();tab='today';render();scrollTo(0,0)")
        taps={'level':'.pill.lvl','streak':'.pill.fire','day':'.card.tap:has(h2)','quest':'.quest.tap >> nth=0','pile':'.pile.tap >> nth=0','badge':'.bdg.tap >> nth=0','buddy_tip':None}
        ok=True
        for name,sel in taps.items():
            if not sel: continue
            await pg.click(sel); n=await pg.locator('#sheet').count(); ok = ok and n==1
            if n: await pg.click('#sheet .btn:has-text("Got it")')
        r['today_taps_open_sheets']=ok
        await pg.click('.tazcard'); r['buddy_tap_tip']= 'number' in (await pg.inner_text('.tazcard .bubble')).lower()
        await pg.click('.pile.tap >> nth=0'); await pg.click('#sheet .btn:has-text("Spend from this pile")')
        r['spend_from_pile_selects']= await pg.evaluate("curPile()===S.piles[0].id")
        await pg.click('nav >> text=Totals'); await pg.click('.day.tap >> nth=0'); r['week_day_sheet']= await pg.locator('#sheet').count()==1; r['no_raw_keys']= 'outL' not in await pg.inner_text('#sheet'); await pg.click('#sheet .btn:has-text("Got it")')
        await pg.click('.row.tap'); r['week_total_sheet']= 'goal' in (await pg.inner_text('#sheet')).lower(); await pg.click('#sheet .btn:has-text("Got it")')
        await pg.click('.pile.tap >> nth=0'); r['week_pile_sheet']= 'This week' in await pg.inner_text('#sheet'); await pg.click('#sheet .btn:has-text("Got it")')
        await pg.click('.langsw >> text=Month'); await pg.click('.card.tap'); r['month_sheet']= await pg.locator('#sheet').count()==1; await pg.click('#sheet .btn:has-text("Got it")')
        await pg.click('.entry.tap >> nth=0'); r['month_source_sheet']= '+$' in await pg.inner_text('#sheet'); await pg.click('#sheet .btn:has-text("Got it")')
        await pg.evaluate("wkMode='week'")
        await pg.click('nav >> text=Log'); await pg.click('.row.tap >> nth=0'); r['log_day_sheet']= await pg.locator('#sheet').count()==1; await pg.click('#sheet .btn:has-text("Got it")')
        # ---- shop + quarterly taxes + bug regressions ----
        await pg.evaluate("tab='today';render()")
        await pg.click('nav >> text=Shop'); r['shop_tab']= 'Driver gear' in await pg.inner_text('#app')
        r['shop_has_bags']= 'Insulated delivery bag' in await pg.inner_text('#app')
        await pg.click('.shopit >> nth=0'); r['shop_item_sheet']= 'see it on amazon' in (await pg.inner_text('#sheet')).lower()
        await pg.click('#sheet .btn:has-text("Got it")')
        r['shop_url_ok']= await pg.evaluate("shopUrl('insulated bag')==='https://www.amazon.com/s?k=insulated%20bag&tag=baristaboricu-20'")
        r['shop_url_tag']= await pg.evaluate("SHOP.tag==='baristaboricu-20'")
        r['disclosure_shown']= 'Amazon Associate' in await pg.inner_text('#app')
        await pg.click('.shopcats .chip >> nth=2'); r['shop_cat_switch']= 'Dash cam' in await pg.inner_text('#app')
        await pg.click('nav >> text=Drive')
        r['quarterly_line']= await pg.evaluate("nextTaxDue()==='2027-01-15'") and 'Next IRS estimated payment' in await pg.inner_text('#app')
        await pg.click('.qtax'); r['quarterly_sheet']= 'estimated payments' in await pg.inner_text('#sheet'); await pg.click('#sheet .btn:has-text("Got it")')
        await pg.fill('#ocPay','15'); await pg.fill('#ocMi','10'); await pg.evaluate("render()")
        r['verdict_survives_render']= 'TAKE IT' in await pg.inner_text('#ocOut')
        await pg.evaluate("S.income=[];S.out=[];S.off=[];S.shifts=[{id:'z',date:todayKey(),s:1,e:20,t0:null,t1:null,hrs:1,apps:[],inc:null}];save();render()")
        r['shift_counts_as_logged_day']= await pg.evaluate("loggedDay(todayKey())")
        await pg.fill('#odoIn','3000'); await pg.press('#odoIn','Enter'); r['enter_starts_shift']= await pg.evaluate("!!activeShift()")
        await pg.evaluate("activeShift().t0=Date.now()-20*3.6e6;window.prompt=()=> '8';save();render()")
        await pg.fill('#odoIn','3100'); await pg.fill('#payIn','90'); await pg.press('#payIn','Enter')
        r['forgot_shift_hours_fixed']= await pg.evaluate("shHours(S.shifts[S.shifts.length-1])===8")
        # driver welcome wizard
        await pg.evaluate("localStorage.clear();S=structuredClone(DEFAULTS);wz=null;tab='setup';render()")
        await pg.click('.wzchip:has-text("Spark")'); await pg.click('.wzchip:has-text("Veho")')
        await pg.fill('.set input >> nth=1','3.59'); await pg.press('.set input >> nth=1','Tab')
        await pg.click('text=Let\'s go')
        r['wizard_applied']= await pg.evaluate("S.picked && S.sources.join()==='DoorDash,Spark,Veho,Other' && S.car.gas===3.59 && S.piles.some(p=>p.name==='Car upkeep')")
        await pg.click('.btn:has-text("Start")'); r['start_goes_to_drive']= await pg.evaluate("tab==='drive'")
        # tips + 2027
        r['irs_2027']= await pg.evaluate("irsRate('2027-01-01')===0.765 && irsRate('2026-12-31')===0.76 && irsRate('2026-06-30')===0.725")
        await pg.evaluate("S.shifts=[];S.income=[];S.tipYr={};taxYr=null;tab='drive';save();render()")
        await pg.fill('#odoIn','5000'); await pg.click('text=Start shift'); await pg.fill('#odoIn','5050'); await pg.fill('#payIn','100'); await pg.fill('#tipIn','150'); await pg.click('text=End shift')
        r['tips_over_pay_blocked']= await pg.evaluate("!!activeShift()")
        await pg.fill('#tipIn','60'); await pg.click('text=End shift')
        r['tips_saved_not_double']= await pg.evaluate("shTip(S.shifts[0])===60 && shPay(S.shifts[0])===100 && S.income.length===1")
        r['tips_row']= '$60' in await pg.inner_text('#tipRow')
        await pg.click('#tipRow'); r['tips_sheet']= '25,000' in await pg.inner_text('#sheet'); await pg.screenshot(path='/tmp/tips_sheet.png'); await pg.click('#sheet .btn:has-text("Got it")')
        await pg.evaluate("window.prompt=()=> '31,000';setYearTips()"); r['tips_typed_total']= await pg.evaluate("yearTips(taxYear())===31000")
        await pg.evaluate("window.prompt=()=> '';setYearTips()"); r['tips_back_to_shifts']= await pg.evaluate("yearTips(taxYear())===60")
        r['january_keeps_last_year']= await pg.evaluate("(()=>{const y=S.shifts[0].date.slice(0,4),n=String(+y+1);taxYr=null;return taxYear(n+'-01-02')===y&&taxYear(n+'-05-01')===n})()")
        await pg.evaluate("S.lang='es';render()"); r['tips_es']= 'Propinas en' in await pg.inner_text('#tipRow'); await pg.evaluate("S.lang='en';render()")
        await pg.evaluate("document.getElementById('taxYrSw').scrollIntoView({block:'center'})"); await pg.wait_for_timeout(1500); await pg.screenshot(path='/tmp/tips_card.png')
        r['errors']=errs
        print(json.dumps(r,indent=1)); await b.close()
        bad=[k for k,v in r.items() if v is False]
        print('FAILED:',bad) if bad or errs else print('ALL PASS')
        sys.exit(1 if bad or errs else 0)
asyncio.run(main())
