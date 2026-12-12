#!/usr/bin/env python3
"""멍게가전샵 검증 · 스크린샷 (로컬/라이브 공용)

  python3 check.py                      # 로컬 http server
  python3 check.py https://...          # 라이브
환경: 로컬 실행 시 상위 디렉터리에서 `python3 -m http.server` 를 이미 띄워 둔다.
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8977/index.html'
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DL = os.path.join(ROOT, 'downloads')
TAG = 'live' if URL.startswith('http') and '127.0.0.1' not in URL else 'local'

OVERFLOW_JS = """() => {
  const vw = window.innerWidth;
  const out = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (cs.position === 'fixed') continue;
    if (r.right > vw + 1 || r.left < -1) {
      let p = el.parentElement, clipped = false;
      while (p && p !== document.documentElement) {
        const ps = getComputedStyle(p);
        if (['hidden','clip','auto','scroll'].includes(ps.overflowX)) {
          const pr = p.getBoundingClientRect();
          if (pr.width > 0 && pr.height > 0) { clipped = true; break; }
        }
        p = p.parentElement;
      }
      if (clipped) continue;
      out.push({tag: el.tagName.toLowerCase(), cls: (el.className||'').toString().slice(0,50),
                r: Math.round(r.right), txt: (el.textContent||'').trim().slice(0,30)});
    }
  }
  return {vw, scrollW: document.documentElement.scrollWidth, total: out.length, items: out.slice(0,10)};
}"""

INFO_JS = """() => ({
  title: document.title,
  cards: document.querySelectorAll('#grid .card').length,
  count: (document.querySelector('#cnt')||{textContent:''}).textContent,
  imgs: [...document.images].map(i => ({src: i.getAttribute('src'), ok: i.complete && i.naturalWidth > 0, w: i.naturalWidth})),
  pretendard: document.fonts.check('16px "Pretendard"'),
  font: getComputedStyle(document.body).fontFamily.slice(0,30),
  bodyH: document.body.scrollHeight,
  h1: (document.querySelector('h1')||{innerText:''}).innerText.replace(/\\n/g,' ')
})"""


def snap(pg, name):
    pg.screenshot(path=os.path.join(DL, name))
    return name


def run():
    report = {'url': URL, 'tag': TAG}
    with sync_playwright() as p:
        b = p.chromium.launch()

        # ── PC 1280×800 ──
        ctx = b.new_context(viewport={'width': 1280, 'height': 800}, device_scale_factor=1)
        pg = ctx.new_page()
        errs, failed, statuses = [], [], []
        pg.on('pageerror', lambda e: errs.append('pageerror:' + str(e)))
        pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)
        pg.on('requestfailed', lambda r: failed.append(r.url + ' :: ' + (r.failure or '')))
        pg.on('response', lambda r: statuses.append((r.status, r.url)))
        resp = pg.goto(URL, wait_until='networkidle', timeout=60000)
        pg.wait_for_timeout(1200)
        report['http'] = {'status': resp.status, 'url': pg.url}
        report['pc'] = {'info': pg.evaluate(INFO_JS), 'overflow': pg.evaluate(OVERFLOW_JS)}
        snap(pg, f'appliances_{TAG}_pc.png')

        # ── 주문서(체크아웃) 모달 ──
        pg.evaluate("() => window.scrollTo(0,0)")
        pg.click('#grid .card .b-order')
        pg.wait_for_timeout(700)
        pay_y = pg.evaluate("""() => {
          const el = document.querySelector('#payBank');
          const m = document.querySelector('#modal');
          if (!el || !m) return null;
          const r = el.getBoundingClientRect();
          return {top: Math.round(r.top), visible: r.top >= 0 && r.top < window.innerHeight,
                  modalScrollTop: m.scrollTop, docH: m.scrollHeight};
        }""")
        if pay_y and not pay_y['visible']:
            pg.evaluate("""() => {
              const el = document.querySelector('#payBank');
              const m = document.querySelector('#modal');
              m.scrollTop = el.getBoundingClientRect().top + m.scrollTop - 150;
            }""")
            pg.wait_for_timeout(400)
        report['checkout'] = pg.evaluate("""() => ({
          open: document.querySelector('#modal').classList.contains('open'),
          title: (document.querySelector('#sheetTitle')||{innerText:''}).innerText,
          rows: [...document.querySelectorAll('#sheet .dep-row')].map(r => r.innerText.replace(/\\n/g,' ')),
          note: [...document.querySelectorAll('#sheet .dep-note')].map(n => n.innerText),
          cardBadge: [...document.querySelectorAll('#sheet .pg-badge')].map(n => n.innerText),
          cardNote: [...document.querySelectorAll('#sheet .pg-note')].map(n => n.innerText),
          fine: [...document.querySelectorAll('#sheet .fine')].map(n => n.innerText),
          bankOn: document.querySelector('#payBank').classList.contains('on')
        })""")
        snap(pg, f'appliances_{TAG}_checkout.png')

        # ── 주문 접수 확인 화면까지 동작 확인 ──
        pg.fill('#oName', '김테스트')
        pg.fill('#oPhone', '010-1234-5678')
        pg.fill('#oAddr', '광주 북구 우치로 284 1층 1호')
        pg.click('#paySubmit')
        pg.wait_for_timeout(600)
        report['confirm'] = pg.evaluate("""() => ({
          heading: (document.querySelector('#sheet .confirm h3')||{innerText:''}).innerText,
          text: (document.querySelector('#sheet .confirm p')||{innerText:''}).innerText.replace(/\\n/g,' | '),
          rows: [...document.querySelectorAll('#sheet .confirm-box .dep-row')].map(r => r.innerText.replace(/\\n/g,' ')),
          note: [...document.querySelectorAll('#sheet .confirm-box .dep-note')].map(n => n.innerText),
          overflowY: document.documentElement.scrollWidth - window.innerWidth
        })""")
        snap(pg, f'appliances_{TAG}_confirm.png')
        pg.click('#sheet [data-close]')
        pg.wait_for_timeout(300)
        report['pc_errors'] = errs
        report['failed_requests'] = failed
        imgs = {}
        for st, u in statuses:
            if '/img/' in u or u.endswith('.png'):
                imgs[u.split('/')[-1]] = st
        fonts = {u.split('/')[-1]: st for st, u in statuses if '/fonts/' in u}
        report['img_status'] = imgs
        report['font_status'] = fonts
        report['http_status_dist'] = {str(k): v for k, v in
                                     sorted({s: sum(1 for x, _ in statuses if x == s) for s, _ in statuses}.items())}
        ctx.close()

        # ── 모바일 390×844 ──
        ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                             is_mobile=True, has_touch=True,
                             user_agent=('Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) '
                                         'AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 '
                                         'Mobile/15E148 Safari/604.1'))
        mg = ctx2.new_page()
        merrs, mfailed = [], []
        mg.on('pageerror', lambda e: merrs.append('pageerror:' + str(e)))
        mg.on('console', lambda m: merrs.append('console:' + m.text) if m.type == 'error' else None)
        mg.on('requestfailed', lambda r: mfailed.append(r.url))
        mresp = mg.goto(URL, wait_until='networkidle', timeout=60000)
        mg.wait_for_timeout(1200)
        report['mobile'] = {'status': mresp.status, 'info': mg.evaluate(INFO_JS),
                            'overflow': mg.evaluate(OVERFLOW_JS)}
        snap(mg, f'appliances_{TAG}_mobile.png')
        # 모바일 주문서
        mg.evaluate("() => document.querySelector('#grid .card .b-order').scrollIntoView({block:'center'})")
        mg.wait_for_timeout(300)
        mg.click('#grid .card .b-order')
        mg.wait_for_timeout(700)
        report['mobile_checkout'] = mg.evaluate("""() => ({
          open: document.querySelector('#modal').classList.contains('open'),
          rows: [...document.querySelectorAll('#sheet .dep-row')].map(r => r.innerText.replace(/\\n/g,' ')),
          ovf: document.documentElement.scrollWidth - window.innerWidth
        })""")
        snap(mg, f'appliances_{TAG}_mobile_checkout.png')
        report['mobile_errors'] = merrs
        report['mobile_failed'] = mfailed
        ctx2.close()
        b.close()

    info = report['pc']['info']
    ok_imgs = [i['src'] for i in info['imgs'] if i['ok']]
    checks = {
        'http_200': report['http']['status'] == 200,
        'mobile_200': report['mobile']['status'] == 200,
        'cards_rendered': info['cards'] == 12,
        'images_all_loaded': len(ok_imgs) == 13,
        'images_all_200': all(v == 200 for v in report['img_status'].values()) and len(report['img_status']) >= 13,
        'fonts_200': len(report['font_status']) >= 3 and all(v == 200 for v in report['font_status'].values()),
        'pretendard_loaded': bool(info['pretendard']),
        'pc_no_hscroll': report['pc']['overflow']['scrollW'] <= report['pc']['overflow']['vw'],
        'pc_no_elem_overflow': report['pc']['overflow']['total'] == 0,
        'mobile_no_hscroll': report['mobile']['overflow']['scrollW'] <= report['mobile']['overflow']['vw'],
        'mobile_no_elem_overflow': report['mobile']['overflow']['total'] == 0,
        'checkout_opens': report['checkout']['open'],
        'bank_rows': report['checkout']['rows'] == ['은행 멍게은행', '계좌번호 000', '예금주 멍게가전샵'],
        'card_pg_notice': any('PG사 점검 중' in x for x in report['checkout']['cardBadge']),
        'card_blocked_note': any('PG사 시스템 점검' in x for x in report['checkout']['cardNote']),
        'order_flow_works': '접수' in report['confirm']['heading'],
        'confirm_rows': report['confirm']['rows'] == ['은행 멍게은행', '계좌번호 000', '예금주 멍게가전샵'],
        'no_js_errors': not errs and not merrs,
        'no_failed_requests': not failed and not mfailed,
    }
    report['checks'] = checks
    print('\n=== CHECKS', TAG, '===')
    for k, v in checks.items():
        print(('OK   ' if v else 'FAIL ') + k)
    print('pc info:', json.dumps(info, ensure_ascii=False)[:600])
    print('checkout:', json.dumps(report['checkout'], ensure_ascii=False))
    print('confirm:', json.dumps(report['confirm'], ensure_ascii=False))
    print('mobile:', json.dumps(report['mobile']['info'], ensure_ascii=False)[:400])
    print('mobile checkout:', json.dumps(report['mobile_checkout'], ensure_ascii=False))
    print('img status:', json.dumps(report['img_status'], ensure_ascii=False))
    print('font status:', json.dumps(report['font_status'], ensure_ascii=False))
    print('http:', report['http'], 'mobile http:', report['mobile']['status'])
    print('errors:', errs, merrs)
    print('failed:', failed, mfailed)
    with open(os.path.join(DL, f'appliances_{TAG}_check.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    print('FAILED:', [k for k, v in checks.items() if not v])


if __name__ == '__main__':
    run()
