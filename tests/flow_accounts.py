import asyncio,sys,json,random,urllib.request; sys.path.insert(0,'/home/claude')
from pwlib2 import *
def state(): return json.load(urllib.request.urlopen('http://localhost:3312/__state'))
async def main():
    async with async_playwright() as p:
        errs=[]
        b,ctx,pg=await setup(p,errs)
        r=random.randint(1000,9999); A=f'용사A{r}'; B=f'용사B{r}'
        print('1 A short pw', await gate(pg,'signup',A,'12'))
        print('2 A signup', await gate(pg,'signup',A,'passA1'))
        st=state(); aid=[k for k,v in st['profiles'].items() if v['nickname']==A][0]
        print('   server after A signup', st['saves'].get(aid))
        # give A progress server-side, newer than local
        urllib.request.urlopen(f'http://localhost:3312/__setcrystals?id={aid}&v=999')
        # reload: session restore should auto-login A; local ts older than cloud -> cloud wins
        print('3 A reload auto', await gate(pg,'none','',''))
        # logout via account modal
        await pg.evaluate("document.getElementById('btnOpenAccount').click()")
        await pg.wait_for_timeout(300)
        print('   who', await pg.inner_text('#accWhoAmI'))
        await pg.evaluate("document.getElementById('btnAccLogout').click()"); await pg.wait_for_timeout(2500)
        print('5 after logout gate open?', await pg.evaluate("!document.getElementById('loginGateModal').classList.contains('hidden')"))
        print('6 B signup same browser', await gate(pg,'signup',B,'passB1'))
        st=state(); bid=[k for k,v in st['profiles'].items() if v['nickname']==B][0]
        print('   server B save', st['saves'].get(bid), ' A save', st['saves'].get(aid))
        await pg.evaluate("document.getElementById('btnOpenAccount').click()"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.getElementById('btnAccLogout').click()"); await pg.wait_for_timeout(2500)
        print('7 dup nickname signup (A)', await gate(pg,'signup',A,'passXX'))
        print('8 wrong pw login A', await gate(pg,'login',A,'wrongpw'))
        print('9 login A', await gate(pg,'login',A,'passA1'))
        print('   dev tools visible?', await pg.evaluate("!document.getElementById('devToolsWrap').classList.contains('hidden')"))
        await pg.evaluate("document.getElementById('btnOpenAccount').click()"); await pg.wait_for_timeout(300)
        await pg.evaluate("document.getElementById('btnAccLogout').click()"); await pg.wait_for_timeout(2500)
        print('10 guest after A', await gate(pg,'none','',''))
        await pg.click('#btnGateGuest'); await pg.wait_for_timeout(800)
        print('   guest crystals', await pg.inner_text('#vilCrystals'), 'badge', await pg.inner_text('#vilAccBadge'))
        # dev flag
        urllib.request.urlopen(f'http://localhost:3312/__setdev?id={aid}')
        print('11 login A dev', await gate(pg,'login',A,'passA1'))
        print('   dev tools visible?', await pg.evaluate("!document.getElementById('devToolsWrap').classList.contains('hidden')"))
        ls = await pg.evaluate("JSON.stringify(Object.keys(localStorage))")
        print('   localStorage keys', ls)
        pwleak = await pg.evaluate("Object.values(localStorage).some(v=>v.includes('passA1'))")
        print('   password in localStorage?', pwleak)
        print('ERRS', errs)
        print('LOG', state()['log'][-12:])
        await b.close()
asyncio.run(main())
