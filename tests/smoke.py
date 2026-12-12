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
        await pg.click('text=I have a job'); await pg.click('text=Start'); await pg.click('nav >> text=Today')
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
        for t in ['plan','week','history','setup']: await pg.evaluate(f"tab='{t}';render()")
        r['errors']=errs
        print(json.dumps(r,indent=1)); await b.close()
        bad=[k for k,v in r.items() if v is False]
        print('FAILED:',bad) if bad or errs else print('ALL PASS')
        sys.exit(1 if bad or errs else 0)
asyncio.run(main())
