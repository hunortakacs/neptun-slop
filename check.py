# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Crawl every Neptun menu page with the built theme and report what it fails to cover.

Needs a logged-in Neptun tab in a Chrome started with --remote-debugging-port=9222 (see README).
Flags near-white surfaces, text under 3:1 contrast, the same two after hovering, and nested double corners.
Exits 1 when anything is flagged.
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'check-output'
BASE = 'https://neptun.bme.hu/hallgatoi/'
MENU_GROUPS = ['Tanulmányok', 'Tárgyak', 'Vizsgák', 'Pénzügyek', 'Ügyintézés', 'Információk', 'Kedvencek']
HOVERABLE = ('a, button, [role=button], [role=menuitem], [role=tab], .mat-mdc-row, tr, .mat-expansion-panel-header, '
             '.mat-mdc-list-item, neptun-card, neptun-list-item, neptun-card-list-item')
HOVERS_PER_PAGE = 12

CHECK = r"""() => {
  const rgba = c => { const m = (c.match(/[\d.]+/g) || []).map(Number); return m.length >= 3 ? [m[0], m[1], m[2], m.length > 3 ? m[3] : 1] : null; };
  const L = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratio = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const bgOf = el => { for (let x = el; x; x = x.parentElement) { const c = rgba(getComputedStyle(x).backgroundColor); if (c && c[3] > 0.5) return c; } return [3, 7, 18, 1]; };
  const name = e => { const p = []; for (let x = e; x && x !== document.body && p.length < 3; x = x.parentElement) p.unshift(x.tagName.toLowerCase() + (typeof x.className === 'string' && x.className ? '.' + x.className.trim().split(/\s+/).filter(k => !k.startsWith('ng-') && !k.startsWith('cdk-')).slice(0, 2).join('.') : '')); return p.join('>'); };
  const vis = e => { const r = e.getBoundingClientRect(); const c = getComputedStyle(e); return r.width > 4 && r.height > 4 && c.visibility !== 'hidden' && c.opacity !== '0' && r.bottom > 0 && r.top < innerHeight * 3; };
  const issues = [];
  for (const e of document.querySelectorAll('body *')) {
    if (e.closest('.slop-orb-layer') || !vis(e)) continue;
    const cs = getComputedStyle(e); const c = rgba(cs.backgroundColor); const r = e.getBoundingClientRect();
    if (c && c[3] > 0.5 && c[0] + c[1] + c[2] > 600 && r.width * r.height > 600 && !['IMG', 'svg', 'path', 'CANVAS', 'INPUT'].includes(e.tagName))
      issues.push('LIGHT-BG ' + name(e) + ' ' + cs.backgroundColor);
    if ([...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) {
      const fg = rgba(cs.color);
      if (fg && fg[3] > 0.3) { const k = ratio(fg, bgOf(e)); if (k < 3) issues.push('LOW-CONTRAST ' + k.toFixed(2) + ' ' + name(e) + ' "' + e.textContent.trim().slice(0, 30) + '"'); }
    }
    if (c && c[3] >= 0.3 && parseFloat(cs.borderTopLeftRadius) >= 2 && r.width * r.height >= 2000) {
      for (let p = e.parentElement, k = 0; p && k < 3; p = p.parentElement, k++) {
        const pc = getComputedStyle(p); const pb = rgba(pc.backgroundColor); const pr = p.getBoundingClientRect();
        if (pb && pb[3] > 0.3 && parseFloat(pc.borderTopLeftRadius) > 2 && Math.abs(pr.left - r.left) < 10 && Math.abs(pr.top - r.top) < 10 && pc.backgroundColor !== cs.backgroundColor) {
          issues.push('DOUBLE-RADIUS ' + name(p) + ' around ' + name(e));
          break;
        }
      }
    }
  }
  return [...new Set(issues)];
}"""

HOVER_CHECK = r"""e => {
  const rgba = c => { const m = (c.match(/[\d.]+/g) || []).map(Number); return m.length >= 3 ? [m[0], m[1], m[2], m.length > 3 ? m[3] : 1] : null; };
  const L = ([r, g, b]) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const bgOf = el => { for (let x = el; x; x = x.parentElement) { const c = rgba(getComputedStyle(x).backgroundColor); if (c && c[3] > 0.5) return c; } return [3, 7, 18, 1]; };
  const out = [];
  const label = e.tagName.toLowerCase() + '.' + String(e.className).split(' ').slice(0, 2).join('.');
  const own = rgba(getComputedStyle(e).backgroundColor);
  if (own && own[3] > 0.5 && own[0] + own[1] + own[2] > 600) out.push('HOVER-LIGHT-BG ' + label);
  for (const x of [e, ...e.querySelectorAll('*')]) {
    if (![...x.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const fg = rgba(getComputedStyle(x).color); if (!fg || fg[3] < 0.3) continue;
    const a = L(fg), b = L(bgOf(x)); const k = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    if (k < 3) out.push('HOVER-LOW-CONTRAST ' + k.toFixed(2) + ' ' + label + ' "' + x.textContent.trim().slice(0, 25) + '"');
  }
  return out;
}"""


def discover_routes(pg):
    pg.goto(BASE + 'dashboard', wait_until='networkidle')
    pg.wait_for_timeout(1500)
    pg.click('text=Menü')
    pg.wait_for_timeout(1000)
    found = set()
    for group in MENU_GROUPS:
        try:
            pg.hover(f'.mat-mdc-menu-panel >> text="{group}"', timeout=1500)
            pg.wait_for_timeout(600)
        except Exception:
            continue
        found.update(pg.evaluate("[...document.querySelectorAll('.cdk-overlay-container a[href]')].map(a => a.getAttribute('href'))"))
    menu_issues = pg.evaluate(CHECK)
    pg.keyboard.press('Escape')
    routes = {'dashboard'}
    for href in found:
        if href and href.startswith('/hallgatoi/'):
            routes.add(href.removeprefix('/hallgatoi/').strip('/') or 'dashboard')
    return sorted(routes), menu_issues


def check_page(pg, route):
    pg.wait_for_timeout(1500)
    pg.screenshot(path=OUT / (re.sub(r'[^a-z0-9]+', '_', route) + '.png'), full_page=True)
    issues = pg.evaluate(CHECK)
    hovered = 0
    for el in pg.query_selector_all(HOVERABLE):
        if hovered >= HOVERS_PER_PAGE:
            break
        try:
            if not el.is_visible():
                continue
            el.hover(timeout=800)
            hovered += 1
            issues += el.evaluate(HOVER_CHECK)
        except Exception:
            pass
    pg.mouse.move(0, 0)
    return sorted(set(issues))


def main():
    bundle = ROOT / 'dist' / 'chrome' / 'content.js'
    if not bundle.exists():
        sys.exit('dist/chrome/content.js is missing: run npm run build first')
    OUT.mkdir(exist_ok=True)
    failed = 0
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp('http://localhost:9222')
        ctx = browser.contexts[0]
        tabs = [t for t in ctx.pages if t.url.startswith(BASE) and not t.url.rstrip('/').endswith('/login')]
        if not tabs:
            sys.exit('no logged-in Neptun tab found on port 9222')
        pg = tabs[0]
        pg.set_viewport_size({'width': 1440, 'height': 900})
        pg.add_init_script(bundle.read_text())
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        routes, menu_issues = discover_routes(pg)
        if menu_issues:
            failed += 1
            print('== main menu'); print('\n'.join(menu_issues))
        for route in routes:
            try:
                pg.goto(BASE + route, wait_until='networkidle', timeout=30000)
            except Exception as e:
                failed += 1
                print(f'== {route}: navigation failed: {str(e)[:80]}')
                continue
            if pg.url.rstrip('/').endswith('/login'):
                sys.exit('logged out of Neptun, log in again and rerun')
            issues = check_page(pg, route)
            if issues:
                failed += 1
                print(f'== {route} ({len(issues)})'); print('\n'.join(issues[:25]))
        print(f'{len(routes)} pages checked, {failed} with issues, {len(errors)} page errors')
        for e in errors[:5]:
            print('page error:', e)
    sys.exit(1 if failed or errors else 0)


if __name__ == '__main__':
    main()
