"""오류 기록·F1 신고 흐름 테스트 (가짜 서버 http://localhost:3312 필요)"""
import asyncio, sys, json, random, urllib.request, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pwlib import *
def get(path): return json.load(urllib.request.urlopen('http://localhost:3312' + path))
async def main():
    async with async_playwright() as p:
        errs = []
        b, ctx, pg = await setup(p, errs)
        nick = f'L{random.randint(1000,9999)}'
        # 0) 튕김 흉내: 오래된 '살아있는 세션' 기록을 심어 두고 접속
        await pg.goto('http://localhost:3312/'); await pg.wait_for_timeout(800)
        await pg.evaluate("localStorage.setItem('ae_live_sessions', JSON.stringify({deadbeef:{start:Date.now()-120000, beat:Date.now()-60000, visible:true, floor:7, phase:'battle', fps:12}}))")
        r = await gate(pg, 'signup', nick, 'pass123')
        print('signup', r['gate_open'] is False)
        await pg.wait_for_timeout(4500)
        # 1) JS 오류 x3 (묶여야 함)
        for _ in range(3):
            await pg.evaluate("setTimeout(() => { throw new Error('테스트 폭발') }, 0)")
        await pg.wait_for_timeout(200)
        # 2) 프리즈 2.5초
        await pg.evaluate("(() => { const t = performance.now(); while (performance.now() - t < 2500) {} })()")
        await pg.wait_for_timeout(4000)
        # 3) 전투 중 F1 → 일시정지 확인 → 신고
        await pg.evaluate("document.getElementById('btnDepartExpedition').click()"); await pg.wait_for_timeout(800)
        await pg.evaluate("document.getElementById('btnStartBattle').click()"); await pg.wait_for_timeout(1200)
        await pg.keyboard.press('F1'); await pg.wait_for_timeout(400)
        print('F1 opens modal', await pg.evaluate("!document.getElementById('reportModal').classList.contains('hidden')"))
        await pg.screenshot(path='/home/claude/s_f1.png')
        await pg.click('#btnReportSend'); await pg.wait_for_timeout(200)
        print('needs category msg:', await pg.inner_text('#reportStatus'))
        await pg.click('#reportCats button:nth-child(1)'); await pg.click('#reportKinds button:nth-child(3)')
        await pg.fill('#reportMemo', '보스 체력이 이상하게 안 닳아요')
        await pg.click('#btnReportSend'); await pg.wait_for_timeout(1500)
        print('status:', (await pg.inner_text('#reportStatus')).replace('\n', ' | '))
        await pg.click('#btnReportSend'); await pg.wait_for_timeout(300)
        # 4) 서버 장애 → 대기줄 → 복구 후 전송
        get('/__faillogs?v=1')
        await pg.evaluate("aeLastReportAt = 0") if False else None
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
        print('Esc closes', await pg.evaluate("document.getElementById('reportModal').classList.contains('hidden')"))
        await pg.evaluate("setTimeout(() => { throw new Error('장애 중 오류') }, 0)"); await pg.wait_for_timeout(4000)
        ob = await pg.evaluate("JSON.parse(localStorage.getItem('ae_log_outbox')||'[]').length")
        print('outbox while down', ob)
        get('/__faillogs?v=0')
        await pg.evaluate("window.dispatchEvent(new Event('online'))"); await pg.wait_for_timeout(2500)
        print('outbox after recover', await pg.evaluate("JSON.parse(localStorage.getItem('ae_log_outbox')||'[]').length"))
        # 5) 게스트(비로그인) 신고
        b2, ctx2, pg2 = await setup(p, errs, b)
        await pg2.goto('http://localhost:3312/'); await pg2.wait_for_timeout(1200)
        await pg2.keyboard.press('F1'); await pg2.wait_for_timeout(300)
        await pg2.click('#reportCats button:nth-child(7)'); await pg2.fill('#reportMemo', '로그인 화면 건의')
        await pg2.click('#btnReportSend'); await pg2.wait_for_timeout(1500)
        print('guest status:', (await pg2.inner_text('#reportStatus')).split('\n')[0])
        L = get('/__logs')
        print('CRASHES:')
        for c in L['crashes']: print('  ', c['code'], '|', c['message'][:70], '| x', c['repeat_count'], '| user', bool(c['user_id']), '| floor', c['context'].get('floor'), 'fps', c['context'].get('fps'))
        print('REPORTS:')
        for r in L['reports']: print('  ', r['ticket'], r['category'], r['kind'], r['memo'], '| state', r['state'], '| user', bool(r['user_id']), '| snap roster', len((r.get('snapshot') or {}).get('roster', [])))
        print('page errors (expected: 테스트 폭발/장애 중 오류 only):', [e[:60] for e in errs])
        await b.close()
asyncio.run(main())
