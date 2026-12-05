import asyncio, json
from playwright.async_api import async_playwright
TW=open('/home/claude/tw/tw.css').read()
SB=open('/home/claude/tw/node_modules/@supabase/supabase-js/dist/umd/supabase.js').read()
async def setup(p, errs, browser=None):
    b = browser or await p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = await b.new_context(viewport={'width':1366,'height':820})
    async def tw(route): await route.fulfill(status=200, content_type='application/javascript', body="(function(){var s=document.createElement('style');s.textContent="+json.dumps(TW)+";document.head.appendChild(s);})();")
    await ctx.route('https://cdn.tailwindcss.com/**', tw)
    await ctx.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(status=200, content_type='text/css', body=''))
    async def jsd(route):
        if '@supabase/supabase-js' in route.request.url: await route.fulfill(status=200, content_type='application/javascript', body=SB)
        else: await route.abort()
    await ctx.route('https://cdn.jsdelivr.net/**', jsd)
    pg = await ctx.new_page()
    pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
    pg.on('console', lambda m: errs.append('CONSOLE '+m.type+' '+m.text) if m.type=='error' and 'Failed to load' not in m.text else None)
    return b, ctx, pg
async def gate(pg, mode, nick, pw, url='http://localhost:3312/'):
    await pg.goto(url); await pg.wait_for_timeout(1500)
    if await pg.evaluate("!document.getElementById('loginGateModal').classList.contains('hidden')"):
        if mode=='signup':
            await pg.click('#tabGateSignup'); await pg.fill('#gatePasswordConfirm',pw)
        else:
            await pg.click('#tabGateLogin')
        await pg.fill('#gateNickname',nick); await pg.fill('#gatePassword',pw)
        await pg.click('#btnGateLogin'); await pg.wait_for_timeout(1500)
    return {'msg': await pg.inner_text('#gateStatusMsg'), 'crys': await pg.inner_text('#vilCrystals'), 'gate_open': await pg.evaluate("!document.getElementById('loginGateModal').classList.contains('hidden')"), 'badge': await pg.inner_text('#vilAccBadge')}
