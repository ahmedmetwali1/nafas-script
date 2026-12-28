"""نبض الاسكربت: صفحة واحدة بلا مكتبات ولا إنترنت."""
import html
import re

import speech as S

CSS = '''
:root{--bg:#f5f8f8;--card:#fff;--ink:#10201f;--mut:#5a6b6a;--line:#dbe4e3;--acc:#0b7a75;--soft:#0b7a7522;--hot:#c2410c;--ok:#2f7d32}
@media(prefers-color-scheme:dark){:root{--bg:#0d1514;--card:#14201f;--ink:#e6efee;--mut:#93a5a3;--line:#263432;--acc:#3fbdb4;--soft:#3fbdb426;--hot:#ff8a5c;--ok:#7cc57f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 "IBM Plex Sans Arabic","Noto Sans Arabic","Segoe UI",Tahoma,sans-serif}
main{max-width:1040px;margin:auto;padding:40px 24px 64px}h1{font-size:38px;line-height:1.25;margin:0}h2{font-size:18px;margin:36px 0 10px}
.sub{color:var(--mut);margin:6px 0 24px}.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:20px;overflow-x:auto}
svg{display:block;width:100%;min-width:760px;height:auto}text{fill:var(--ink);font-family:inherit}.m{fill:var(--mut)}
.b{cursor:pointer;outline-offset:3px}.b .hit{fill:transparent}.b:hover .hit,.b.on .hit,.b:focus .hit{fill:var(--soft)}
.heard{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}.heard div{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}.heard b{display:block;color:var(--acc);font-size:14px}
table{width:100%;border-collapse:collapse}td{padding:10px 8px;border-top:1px solid var(--line);vertical-align:top}tr:first-child td{border:0}
td:first-child{color:var(--mut);white-space:nowrap;font-variant-numeric:tabular-nums;width:1%}td:nth-child(2){white-space:nowrap;color:var(--mut);width:1%}tr.on td{background:var(--soft)}
.n{color:var(--mut);font-size:14px}ul{margin:0;padding-inline-start:20px}li{margin:4px 0}.must li::marker{color:var(--hot)}.good li::marker{color:var(--ok)}
'''
JS = '''
const f=i=>{document.querySelectorAll('[data-i]').forEach(e=>e.classList.toggle('on',e.dataset.i===i))};
document.querySelectorAll('[data-i]').forEach(e=>{e.addEventListener('mouseenter',()=>f(e.dataset.i));e.addEventListener('focus',()=>f(e.dataset.i));
e.addEventListener('click',()=>{f(e.dataset.i);if(e.tagName==='g')document.querySelector('tr[data-i="'+e.dataset.i+'"]').scrollIntoView({block:'center',behavior:'smooth'})})});
'''
e = html.escape


def chart(sc):
    W, X0, X1 = 1000, 20, 980
    T = max(sc['total'], .1)
    beats = [b for b in sc['beats'] if b['lines']]

    def x(t):
        return X0 + (X1 - X0) * t / T

    def y(v):
        return 236 - v * 18
    loops = {}
    for b in beats:
        for q in b['open']:
            loops[q] = [b['start'], None]
        for q in b['close']:
            if q in loops:
                loops[q][1] = b['end']
    base = 300
    H = base + 30 * max(1, len(loops)) + 50
    o = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="منحنى الشعور والأسئلة المفتوحة والأنفاس عبر الزمن" direction="ltr">']
    o.append(f'<rect x="{x(0)}" y="40" width="{x(min(5, T)) - x(0):.1f}" height="196" fill="var(--soft)"/>'
             f'<text x="{x(0) + 8}" y="60" font-size="13" class="m" text-anchor="start">0–5s</text>')
    step = next(s for s in (5, 10, 15, 30, 60, 120, 300, 600) if T / s <= 13 or s == 600)
    t = 0
    while t <= T:
        lab = f'{t // 60}:{t % 60:02}' if T > 90 else f'{t}s'
        o.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="236" y2="241" stroke="var(--mut)"/><text x="{x(t):.1f}" y="258" font-size="13" class="m" text-anchor="middle">{lab}</text>')
        t += step
    o.append(f'<line x1="{X0}" x2="{X1}" y1="236" y2="236" stroke="var(--line)"/>')
    pts = [((b['start'] + b['end']) / 2, b['level']) for b in beats if b['level'] is not None]
    if pts:
        P = [(x(0), y(pts[0][1]))] + [(x(a), y(v)) for a, v in pts] + [(x(T), y(pts[-1][1]))]
        d = f'M{P[0][0]:.1f},{P[0][1]:.1f}'
        for (a, b_), (c, d_) in zip(P, P[1:]):
            h = (a + c) / 2
            d += f' C{h:.1f},{b_:.1f} {h:.1f},{d_:.1f} {c:.1f},{d_:.1f}'
        o.append(f'<path d="{d} L{x(T):.1f},236 L{x(0):.1f},236 Z" fill="var(--soft)"/><path d="{d}" fill="none" stroke="var(--acc)" stroke-width="2.5"/>')
    top = max((v for _, v in pts), default=None)
    done, last_x = False, {0: -99, 1: -99}
    for i, b in enumerate(beats):
        a, z = x(b['start']), x(b['end'])
        o.append(f'<g class="b" tabindex="0" data-i="{i}"><title>{e(b["name"])}: {b["start"]:.1f}–{b["end"]:.1f}s</title><rect class="hit" x="{a:.1f}" y="40" width="{max(1, z - a):.1f}" height="{H - 44}"/>')
        if b['level'] is not None:
            m, peak = (a + z) / 2, b['level'] == top and not done
            done = done or peak
            c = 'var(--hot)' if peak else 'var(--acc)'
            o.append(f'<circle cx="{m:.1f}" cy="{y(b["level"]):.1f}" r="{7 if peak else 5}" fill="{c}" stroke="var(--card)" stroke-width="2"/>')
            lane = 0 if m - last_x[0] > 62 else 1
            last_x[lane] = m
            ty = y(b['level']) - 14 - lane * 17
            o.append(f'<text x="{m:.1f}" y="{ty:.1f}" font-size="{16 if peak else 14}" font-weight="{700 if peak else 500}" text-anchor="middle">{e(b["emotion"])}</text>')
        o.append('</g>')
    yy = base
    o.append(f'<text x="{X1}" y="{yy - 12}" font-size="14" font-weight="600" text-anchor="end" direction="rtl" style="text-anchor:start">ما ينتظره المشاهد</text>')
    for q, (s0, s1) in loops.items():
        end = s1 if s1 is not None else T
        col = 'var(--acc)' if s1 is not None else 'var(--hot)'
        o.append(f'<rect x="{x(s0):.1f}" y="{yy}" width="{x(end) - x(s0):.1f}" height="18" rx="9" fill="{col}" opacity=".85"/>'
                 f'<text x="{x(s0) + 12:.1f}" y="{yy + 14}" font-size="13" direction="rtl" style="fill:var(--card);text-anchor:end">{e(sc["meta"].get(q, q))}</text>')
        yy += 30
    yy += 30
    o.append(f'<text x="{X1}" y="{yy - 12}" font-size="14" font-weight="600" direction="rtl" style="text-anchor:start">الأنفاس</text>')
    for b in beats:
        for l in b['lines']:
            ph = S.phrases(l['text'])
            dur = [S.syllables(p, sc['dialect']) / sc['rate'] for p in ph]
            full = [S.seconds(p, sc['dialect'], sc['rate']) for p in ph]
            k = (l['end'] - l['start']) / (sum(full) or 1)
            t = l['start']
            for p, a_, f in zip(ph, dur, full):
                c = 'var(--hot)' if a_ > 5 else 'var(--ink)'
                o.append(f'<rect x="{x(t):.1f}" y="{yy}" width="{max(2, x(t + a_ * k) - x(t) - 2):.1f}" height="14" rx="4" fill="{c}" opacity=".75"><title>{e(p)}</title></rect>')
                t += f * k
    o.append('</svg>')
    return ''.join(o)


def render(sc, rep):
    n = rep['numbers']
    rows = []
    for i, b in enumerate([b for b in sc['beats'] if b['lines']]):
        said = '<br>'.join(e(re.sub(r'\s+', ' ', S.TAG.sub(' … ', l['text'])).strip()) for l in b['lines'])
        notes = ''.join(f'<div class="n">{e(k)}: {e(v)}</div>' for k, vs in b['notes'].items() for v in vs)
        rows.append(f'<tr data-i="{i}"><td dir="ltr">{b["start"]:.1f}</td><td>{e(b["name"])}</td><td>{said}{notes}</td></tr>')
    lists = ''.join(f'<h2>{t}</h2><div class="card"><ul class="{k}">{"".join(f"<li>{e(v)}</li>" for v in rep[k])}</ul></div>'
                    for k, t in (('must', 'أصلح'), ('look', 'راجع'), ('good', 'سليم')) if rep[k])
    title = e(sc['meta'].get('العنوان') or 'اسكربت')
    m = sc['meta']
    sub = ' · '.join(e(v) for v in (m.get('المنصة'), m.get('اللهجة'), f"{n['seconds']:.0f} ثانية", f"{n['words']} كلمة") if v)
    heard = ''.join(f'<div><b>حتى الثانية {k}</b>{e(v) or "—"}</div>' for k, v in rep['heard'].items())
    return (f'<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>نبض: {title}</title><style>{CSS}</style></head><body><main><h1>{title}</h1><p class="sub">{sub}</p>'
            f'<div class="card">{chart(sc)}</div><h2>ما سمعه المشاهد قبل أن يقرر</h2><div class="heard">{heard}</div>'
            f'<h2>الاسكربت</h2><div class="card"><table>{"".join(rows)}</table></div>{lists}'
            f'<p class="n">الأزمنة مقدّرة من المقاطع الصوتية ما لم تُضبط على ملف صوت. المنحنى نيّة الكاتب، وليس قياساً لمشاعر الجمهور.</p>'
            f'</main><script>{JS}</script></body></html>')
