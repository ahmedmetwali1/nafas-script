#!/usr/bin/env python3
"""نَفَس: فحص اسكربت الفيديو وقياسه وتجهيزه للصوت والصورة. مكتبة Python القياسية فقط.

  nafas.py new     s.md                 قالب فارغ
  nafas.py check   s.md [--json]        الفحص والقياس
  nafas.py blind   s.md --to 3          ما سمعه المشاهد حتى الثانية ٣ فقط
  nafas.py hooks   hooks.txt [-d مصرية]  مقارنة افتتاحيات، واحدة في كل سطر
  nafas.py pulse   s.md -o pulse.html   نبض الاسكربت: المشاعر والأسئلة على خط الزمن
  nafas.py voice   s.md -o voice.md     ورقة الصوت لـ Google AI Studio
  nafas.py calibrate s.md voice.wav     سرعة صوتك أنت
  nafas.py sync    s.md voice.wav       أزمنة كل سطر من الصوت الفعلي (timing.json)
  nafas.py srt     s.md -o s.srt        ترجمة مكتوبة
  nafas.py board   s.md -o board.json   لوحة لمخرج Nuqta Motion 3: شعور كل نبضة وشدتها ومدتها
  nafas.py film    s.md -o film.json    هيكل بالكلام وحده لمراجعة الأزمنة
  nafas.py text    s.md                 الكلام المنطوق وحده
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lexicon as L  # noqa: E402
import speech as S  # noqa: E402

KEYS = {'title': 'العنوان', 'platform': 'المنصة', 'dialect': 'اللهجة', 'duration': 'المدة', 'pace': 'الإيقاع',
        'rate': 'المعدل', 'idea': 'الفكرة', 'promise': 'الوعد', 'viewer': 'المشاهد', 'open': 'مفتوح', 'size': 'المقاس'}
NOTES = {'screen': 'شاشة', 'visual': 'صورة', 'perform': 'أداء', 'source': 'مصدر', 'sound': 'صوت', 'note': 'ملاحظة'}
NUM = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

TEMPLATE = '''---
العنوان:
المنصة: ريلز
اللهجة: مصرية
المدة: 45
الإيقاع: متوسط
المشاهد: من هو، وأين يشاهد، وماذا كان يفعل قبل الفيديو بثانية
الفكرة: جملة واحدة يستطيع المشاهد أن يعيدها لصاحبه
الوعد: ما الذي سيأخذه بنهاية الفيديو
س1: السؤال الذي يجعله ينتظر، بكلماته هو
---

## الخطاف | فضول 7 | +س1
الجملة الأولى هنا.
- شاشة: ثلاث كلمات
- صورة: ما يراه في أول إطار

## التثبيت | توتر 6
الجملة التي تثبت أن الوعد حقيقي.

## الذروة | دهشة 9 | -س1
الإجابة.

## الخاتمة | ارتياح 6
السطر الذي يبقى معه، ثم سؤال واحد سهل الإجابة.
'''


class ScriptError(Exception):
    pass


def number(v, default=None):
    m = re.search(r'\d+(\.\d+)?', str(v).translate(NUM))
    return float(m.group()) if m else default


def load(path):
    raw = Path(path).read_text(encoding='utf-8-sig')
    meta, body = {}, raw
    m = re.match(r'\s*---\s*\n(.*?)\n---\s*\n', raw, re.S)
    if m:
        body = raw[m.end():]
        for line in m.group(1).splitlines():
            if ':' in line:
                k, v = line.split(':', 1)
                k = k.strip()
                meta[KEYS.get(k.lower(), k)] = v.strip()
    d = L.DIALECTS.get(meta.get('اللهجة', 'فصحى').strip().lower())
    if d is None:
        raise ScriptError(f"لهجة غير معروفة: {meta.get('اللهجة')}. المتاح: {'، '.join(sorted(set(L.DIALECTS.values())))}")
    rate = number(meta.get('المعدل')) or S.RATES.get(meta.get('الإيقاع', 'متوسط').strip().lower(), 5.3)
    beats, cur = [], None
    for ln, line in enumerate(body.splitlines(), raw[:len(raw) - len(body)].count('\n') + 1):
        t = line.strip()
        if not t or t.startswith('<!--'):
            continue
        if t.startswith('## '):
            parts = [p.strip() for p in t[3:].split('|')]
            cur = {'name': parts[0], 'line': ln, 'emotion': None, 'level': None, 'open': [], 'close': [], 'lines': [], 'notes': {}}
            for p in parts[1:]:
                loops = re.findall(r'([+\-−])\s*([^\s,+،]+)', p)
                if p[:1] in '+-−' and loops:
                    for sign, name in loops:
                        cur['open' if sign == '+' else 'close'].append(name)
                    continue
                e = L.emotion(re.sub(r'[\d٠-٩./]+.*$', '', p))
                if e is None:
                    raise ScriptError(f"سطر {ln}: شعور غير معروف «{p}». المتاح: {'، '.join(L.EMOTIONS)}")
                cur['emotion'], cur['style'] = e[0], e[2]
                cur['level'] = min(10, number(p, e[1]))
            beats.append(cur)
        elif t.startswith('#'):
            continue
        elif cur is None:
            raise ScriptError(f'سطر {ln}: كلام قبل أول عنوان. ابدأ كل نبضة بسطر مثل: ## الخطاف | فضول 7')
        else:
            n = re.match(r'[-*]\s*([^:：]{2,12})[:：]\s*(.*)', t)
            key = n and NOTES.get(n.group(1).strip().lower(), n.group(1).strip())
            if n and key in NOTES.values():
                cur['notes'].setdefault(key, []).append(n.group(2).strip())
            else:
                cur['lines'].append({'text': re.sub(r'^[-*]\s+', '', t), 'ln': ln})
    if not any(b['lines'] for b in beats):
        raise ScriptError('لا يوجد كلام منطوق في الملف.')
    sc = {'meta': meta, 'dialect': d, 'rate': rate, 'beats': beats, 'path': str(path)}
    clock(sc)
    return sc


def clock(sc, timing=None):
    """يضع لكل سطر بداية ونهاية بالثواني، من التقدير أو من ملف sync."""
    t, i = 0.0, 0
    for b in sc['beats']:
        b['start'] = t
        for l in b['lines']:
            if timing:
                l['start'], l['end'] = timing[i]
                t = l['end']
            else:
                l['start'] = t
                t += S.seconds(l['text'], sc['dialect'], sc['rate'])
                l['end'] = t
            i += 1
        if timing and b['lines']:
            b['start'] = b['lines'][0]['start']
        b['end'] = t
    sc['total'] = t
    return sc


def spoken(sc):
    return [l for b in sc['beats'] for l in b['lines']]


def heard(sc, limit):
    """الكلمات التي اكتمل نطقها قبل الثانية limit."""
    out = []
    for l in spoken(sc):
        toks = re.findall(r'\S+', S.TAG.sub(' ', l['text']))
        span = l['end'] - l['start']
        w = [S.syllables(x, sc['dialect']) / sc['rate'] + S.pause_time(x) for x in toks]
        k = span / (sum(w) or 1)
        t = l['start']
        for x, d in zip(toks, w):
            t += (d - S.pause_time(x)) * k
            if t > limit + 1e-6:
                return ' '.join(out)
            out.append(x)
            t += S.pause_time(x) * k
    return ' '.join(out)


def clean(w):
    return re.sub('[\u064c-\u0652]', '', w)


# ---------------------------------------------------------------- الفحص

def check(sc):
    must, look, good = [], [], []
    d, meta, beats, lines = sc['dialect'], sc['meta'], sc['beats'], spoken(sc)
    full = '\n'.join(l['text'] for l in lines)
    target = number(meta.get('المدة'))
    short = (target or sc['total']) <= 180

    def where(l):
        return f"سطر {l['ln']}"

    # الزمن
    if target:
        gap = (sc['total'] - target) / target
        if abs(gap) > .15:
            must.append(f"المدة المقدرة {sc['total']:.0f}ث والمطلوب {target:.0f}ث: {'احذف' if gap > 0 else 'أضف'} نحو {abs(sc['total'] - target):.0f}ث من الكلام")
        elif abs(gap) > .08:
            look.append(f"المدة المقدرة {sc['total']:.0f}ث والمطلوب {target:.0f}ث")
        else:
            good.append(f"المدة {sc['total']:.0f}ث، قريبة من المطلوب")

    # الافتتاحية
    first = S.sentences(lines[0]['text'])[0]
    ft = S.seconds(first, d, sc['rate'], final=False)
    if re.search(L.GREETING, S.bare(first), re.I):
        look.append('يبدأ بتحية: الثواني الأولى تذهب قبل أن يعرف المشاهد لماذا يبقى. إن أردت السلام فضعه بعد الخطاف')
    if re.search(L.SLOWOPEN, heard(sc, 6), re.I):
        must.append('الافتتاحية تعلن عن الفيديو بدل أن تبدأه. احذف الإعلان وابدأ بالجملة التي بعده')
    if short and ft > 4.5:
        must.append(f'الجملة الأولى طولها {ft:.1f}ث. اجعل أول معنى كامل يصل قبل الثالثة')
    elif short and ft > 3.2:
        look.append(f'الجملة الأولى طولها {ft:.1f}ث؛ جرّب نسخة أقصر من ٣ث')
    else:
        good.append(f'أول معنى كامل يصل في {ft:.1f}ث')
    if not beats[0]['notes'].get('صورة') or not beats[0]['notes'].get('شاشة'):
        look.append('الخطاف بلا «صورة» أو «شاشة»: كثيرون يرون قبل أن يسمعوا')

    # النَّفَس والإيقاع
    long_ = []
    for l in lines:
        for p in S.phrases(l['text']):
            t = S.syllables(p, d) / sc['rate']
            if t > 5:
                long_.append((t, l, p))
    for t, l, p in sorted(long_, key=lambda x: -x[0])[:4]:
        (must if t > 7 else look).append(f"{where(l)}: {t:.1f}ث في نَفَس واحد: «{p[:45]}…» ضع وقفة أو اقسمها")
    sent = [(S.syllables(s, d) / sc['rate'], s) for l in lines for s in S.sentences(l['text'])]
    if len(sent) >= 6:
        ts = [t for t, _ in sent]
        cv = statistics.pstdev(ts) / statistics.mean(ts)
        if cv < .35:
            look.append(f'الجمل متقاربة الطول (تفاوت {cv:.2f}): الأذن تنام. اكسرها بجملة من كلمتين بعد جملة طويلة')
        else:
            good.append(f'إيقاع الجمل متنوع (تفاوت {cv:.2f})')
        starts = [clean(S.words(s)[0]) for _, s in sent if S.words(s)]
        for i in range(len(starts) - 2):
            if starts[i] == starts[i + 1] == starts[i + 2]:
                look.append(f'ثلاث جمل متتالية تبدأ بـ«{starts[i]}»: مقبول إن كان مقصوداً')
                break

    # اللهجة
    leaks = {}
    for l in lines:
        for w in S.words(l['text']):
            c = clean(w)
            for form in (c, c[1:] if c[:1] in 'وف' and len(c) > 3 else c):
                if form in L.LEAK.get(d, {}):
                    leaks.setdefault(form, (L.LEAK[d][form], l))
                    break
            else:
                if d in ('مصرية', 'سعودية', 'شامية') and L.FUTURE.match(c) and not L.FUTURE_NOT.match(c):
                    leaks.setdefault(c, ({'مصرية': 'هـ', 'سعودية': 'بـ / راح', 'شامية': 'رح'}[d] + ' بدل السين', l))
    for w, (fix, l) in list(leaks.items())[:8]:
        look.append(f"{where(l)}: «{w}» غريبة على ال{d}، جرّب: {fix}")

    # الكلام المعلب
    for pat, why in L.STOCK:
        hits = [(m.group().strip(), l) for l in lines for m in re.finditer(pat, l['text'], re.I)]
        if hits:
            look.append(f"{where(hits[0][1])}: «{hits[0][0][:40]}»{' ×%d' % len(hits) if len(hits) > 1 else ''}: {why}")
    for l in lines:
        m = re.search(L.NAMED, S.bare(l['text']))
        if m:
            look.append(f"{where(l)}: «{m.group().strip()}» اسم شعور. أرِه ما فعله الجسد أو اليد أو المكان")

    # الأسئلة المفتوحة
    opened, closed = {}, {}
    for b in beats:
        for q in b['close']:
            if q not in opened:
                must.append(f"نبضة «{b['name']}» تجيب عن «{q}» قبل أن يُفتح")
            closed[q] = b['end']
        for q in b['open']:
            opened[q] = b['start']
    allowed = meta.get('مفتوح', '')
    for q in opened:
        if q not in closed and q not in allowed:
            must.append(f'السؤال «{q}» فُتح ولم يُجب. أجبه، أو اكتب «مفتوح: {q}» في الرأس إن كان للحلقة القادمة')
    unnamed = [q for q in opened if not meta.get(q)]
    if unnamed:
        look.append(f"اكتب نص السؤال في الرأس، مثل «{unnamed[0]}: ليه بكمّل؟». إن لم تجد صياغة فالسؤال غير موجود عند المشاهد")
    if not opened:
        look.append('لا سؤال مفتوحاً (+س1): ما الذي ينتظره المشاهد؟')
    elif closed:
        if all(q in closed for q in opened):
            good.append('كل سؤال فُتح أُجيب')
        last = max(closed.values())
        if sc['total'] - last > max(8, sc['total'] * .25):
            look.append(f"بعد إجابة آخر سؤال يبقى {sc['total'] - last:.0f}ث بلا ما ينتظره أحد: اختصر أو افتح سؤالاً")
        if min(closed.values()) < sc['total'] * .3 and len(opened) == 1:
            look.append('السؤال الوحيد أُجيب في الثلث الأول. افتح غيره قبل أن تغلقه')

    # منحنى الشعور
    em = [b for b in beats if b['level'] is not None]
    if len(em) < len(beats) * .7:
        look.append('أكثر النبضات بلا شعور محدد. اكتب بعد العنوان: | دهشة 8')
    elif len(em) >= 3:
        lv = [b['level'] for b in em]
        if max(lv) - min(lv) < 3:
            must.append(f'المنحنى مسطح (من {min(lv):.0f} إلى {max(lv):.0f}): لا ذروة بلا هدوء قبلها')
        pk = em[lv.index(max(lv))]
        pos = (pk['start'] + pk['end']) / 2 / (sc['total'] or 1)
        if pos < .4:
            look.append(f"أعلى شعور في «{pk['name']}» عند {pos:.0%} من الفيديو: ما بعده هبوط")
        else:
            good.append(f"الذروة في «{pk['name']}» عند {pos:.0%}")
        if em[-1]['level'] <= 2:
            look.append('الخاتمة خافتة جداً. الذاكرة تحفظ الذروة والنهاية')
        if len({b['emotion'] for b in em}) == 1:
            look.append('شعور واحد من البداية للنهاية: أين التحوّل؟')

    # الادعاءات والوعود
    for b in beats:
        txt = ' '.join(l['text'] for l in b['lines'])
        m = re.search(L.CLAIM, txt, re.I)
        if m and not b['notes'].get('مصدر'):
            must.append(f"نبضة «{b['name']}»: «{m.group()}» معلومة بلا «- مصدر:»")
        m = re.search(L.RISKY, txt, re.I)
        if m:
            must.append(f"نبضة «{b['name']}»: «{m.group()}» وعد لا يصح في الصحة أو المال. قله بحدوده")

    # الخاتمة
    tail = ' '.join(l['text'] for l in lines if l['end'] > sc['total'] - max(12, sc['total'] * .15))
    m = re.search(L.BAIT, full, re.I)
    if m:
        must.append(f'«{m.group().strip()}» استجداء تفاعل، وميتا تقول إنها تخفض انتشاره. استبدله بسؤال حقيقي')
    m = re.search(L.GENERIC_END, tail, re.I)
    if m:
        look.append(f'«{m.group().strip()}» سؤال لا يُجاب لأنه واسع. اسأل عن شيء واحد حدث له')
    asks = [k for k, p in L.ASKS.items() if re.search(p, tail, re.I)]
    if len(asks) > 1:
        look.append(f"الخاتمة تطلب {len(asks)} أشياء ({'، '.join(asks)}): اطلب واحداً")
    if '؟' in tail or '?' in tail:
        good.append('الخاتمة فيها سؤال')

    # جاهزية الصوت
    dig = [w for l in lines for w in re.findall(r'[0-9٠-٩]+(?:[.,٫٬][0-9٠-٩]+)*%?', l['text'])]
    if dig:
        look.append(f"أرقام مكتوبة خانات ({'، '.join(dig[:4])}): اكتبها كلمات كما تُنطق")
    if d != 'en':
        lat = [w for l in lines for w in re.findall(r"[A-Za-z][A-Za-z'\-]+", S.TAG.sub(' ', l['text']))]
        if lat:
            look.append(f"كلمات لاتينية ({'، '.join(lat[:4])}): جرّب نطقها، أو اكتبها بحروف عربية")
        amb = sorted({w for l in lines for w in S.words(l['text']) if w in L.HOMOGRAPHS})
        if amb:
            look.append('قد يخطئ الصوت في: ' + '، '.join(f'{w} ({L.HOMOGRAPHS[w]})' for w in amb[:4]) + '. شكّل الحرف الفارق')

    you = len(re.findall(r'\b(إنت|انت|أنت|إنتي|انتي|you|your)\b', full, re.I)) + len(re.findall(r'\w{2,}(ك|كم)\b', full))
    nums = {'seconds': round(sc['total'], 1), 'words': sum(len(S.words(l['text'])) for l in lines),
            'syllables': round(sum(S.syllables(l['text'], d) for l in lines)), 'beats': len(beats),
            'first_sentence': round(ft, 1), 'second_person': you}
    return {'must': must, 'look': look, 'good': good, 'numbers': nums,
            'heard': {str(k): heard(sc, k) for k in (1, 3, 5)}}


def show(r):
    n = r['numbers']
    print(f"⏱  {n['seconds']}ث · {n['words']} كلمة · {n['syllables']} مقطعاً · {n['beats']} نبضات\n")
    print('ما سمعه المشاهد:')
    for k, v in r['heard'].items():
        print(f'  حتى {k}ث: {v or "(لا شيء مكتمل)"}')
    for key, title in (('must', '✗ أصلح'), ('look', '◦ راجع'), ('good', '✓ سليم')):
        if r[key]:
            print(f'\n{title}')
            for x in r[key]:
                print('  -', x)
    print('\nهذا فحص صنعة، لا توقع مشاهدات. النص وحده لا يتنبأ بالانتشار.')


# ---------------------------------------------------------------- الصوت

def read_audio(path):
    """عينات أحادية -1..1 ومعدلها. WAV مباشرة، وغيره عبر ffmpeg إن وُجد."""
    import array
    import shutil
    import subprocess
    import tempfile
    import wave
    p = Path(path)
    tmp = None
    if p.suffix.lower() != '.wav':
        if not shutil.which('ffmpeg'):
            raise ScriptError('أعطني WAV، أو ثبّت ffmpeg لقراءة الصيغ الأخرى.')
        tmp = tempfile.TemporaryDirectory()
        out = Path(tmp.name) / 'a.wav'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(p), '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le', str(out)], check=True)
        p = out
    try:
        with wave.open(str(p), 'rb') as w:
            if w.getsampwidth() != 2:
                raise ScriptError('أحتاج WAV بعمق 16 بت.')
            ch, sr = w.getnchannels(), w.getframerate()
            a = array.array('h')
            a.frombytes(w.readframes(w.getnframes()))
    except (wave.Error, EOFError) as e:
        raise ScriptError(f'تعذرت قراءة الصوت: {e}')
    finally:
        if tmp:
            tmp.cleanup()
    if sys.byteorder == 'big':
        a.byteswap()
    return a[::ch], sr


def gaps(a, sr, hop=.02, least=.12):
    n = int(sr * hop)
    e = [max(abs(x) for x in a[i:i + n:2]) for i in range(0, len(a) - n, n)]
    if not e:
        raise ScriptError('ملف الصوت فارغ.')
    s = sorted(e)
    floor, loud = s[int(len(s) * .05)], s[int(len(s) * .9)]
    if loud < 60:
        raise ScriptError('ملف الصوت صامت.')
    th = floor + (loud - floor) * .08
    voiced = [i for i, x in enumerate(e) if x > th]
    first, last = voiced[0] * hop, (voiced[-1] + 1) * hop
    out, prev = [], voiced[0]
    for i in voiced[1:]:
        if (i - prev - 1) * hop >= least:
            out.append(((prev + 1) * hop, i * hop))
        prev = i
    return first, last, out


def align(sc, wav):
    a, sr = read_audio(wav)
    first, last, gs = gaps(a, sr)
    lines = spoken(sc)
    n = len(lines)
    # المتوقع من أول صوت في السطر إلى آخره، فلا تُحسب الوقفات على أطرافه
    core = [re.sub(r'^(\s*<[^<>]+>)+|(<[^<>]+>\s*)+$', '', l['text']) for l in lines]
    exp = [S.seconds(c, sc['dialect'], sc['rate'], final=False) for c in core]
    inner = [len(S.phrases(c)) - 1 for c in core]
    if len(gs) < n - 1:
        raise ScriptError(f'وجدت {len(gs)} وقفة فقط و{n} سطراً. هل هذا صوت الاسكربت نفسه كاملاً؟')
    k = (last - first) / (sum(exp) + .5 * (n - 1) or 1)
    exp = [x * k for x in exp]
    widest = max((q - p for p, q in gs), default=1)
    INF = float('inf')
    # أفضل اختيار للوقفات حدوداً بين الأسطر: طول كل سطر قريب من المتوقع، والوقفة أطول
    cost = {-1: 0.0}
    back = []
    for i in range(n - 1):
        new, b = {}, {}
        for g in range(i, len(gs) - (n - 2 - i)):
            best = INF
            for p, c in cost.items():
                if p >= g:
                    continue
                st = first if p < 0 else gs[p][1]
                dur = gs[g][0] - st
                if dur <= 0:
                    continue
                v = c + ((dur - exp[i]) / (exp[i] + .4)) ** 2 + .06 * min(3, abs(g - p - 1 - inner[i])) - (gs[g][1] - gs[g][0]) / widest * .3
                if v < best:
                    best, b[g] = v, p
            if best < INF:
                new[g] = best
        cost = new
        back.append(b)
    pick = []
    if n > 1:
        def final(g):
            return cost[g] + ((last - gs[g][1] - exp[-1]) / (exp[-1] + .4)) ** 2 + .06 * min(3, abs(len(gs) - 1 - g - inner[-1]))
        g = min(cost, key=final)
        for b in reversed(back):
            pick.append(g)
            g = b[g]
        pick.reverse()
    st, res = first, []
    for g in pick:
        res.append([round(st, 2), round(gs[g][0], 2)])
        st = gs[g][1]
    res.append([round(st, 2), round(last, 2)])
    return res, round(len(a) / sr, 2)


def voice_sheet(sc):
    out = [f"# ورقة الصوت: {sc['meta'].get('العنوان', '')}", '',
           '١. الصق **النص** كما هو في خانة الكلام. ٢. ضع **الأسلوب** في خانة الأسلوب وحده، قصيراً كما هو. '
           '٣. ولّد مقطعاً واحداً أولاً واسمعه قبل الباقي.', '',
           f"اللهجة: {sc['dialect']} · المدة المتوقعة: {sc['total']:.0f}ث · بدون موسيقى أو مؤثرات", '']
    groups = []
    for b in sc['beats']:
        if not b['lines']:
            continue
        st = (b['notes'].get('أداء') or [b.get('style', 'natural')])[0]
        if groups and groups[-1][0] == st:
            groups[-1][1].append(b)
        else:
            groups.append((st, [b]))
    for i, (st, bs) in enumerate(groups, 1):
        out += [f"## {i}. {' + '.join(b['name'] for b in bs)} · نحو {sum(b['end'] - b['start'] for b in bs):.0f}ث", '',
                f'**الأسلوب:** `{st}`', '', '```text', *[l['text'] for b in bs for l in b['lines']], '```', '']
    out += ['بعد التوليد: `nafas.py calibrate` ليتعلم سرعة هذا الصوت، ثم `nafas.py sync` لأزمنة الصورة.', '']
    return '\n'.join(out)


def srt(sc):
    def ts(t):
        ms = int(round(t * 1000))
        return f'{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}'
    out, n = [], 1
    for t0, t1, p in captions(sc):
        out += [str(n), f'{ts(t0)} --> {ts(t1)}', p, '']
        n += 1
    return '\n'.join(out)


def captions(sc, most=6):
    """مقاطع من ست كلمات على الأكثر، بأزمنتها."""
    for l in spoken(sc):
        chunks = []
        for p in S.phrases(l['text']):
            w = p.split()
            k = max(1, -(-len(w) // most))
            size = -(-len(w) // k)
            chunks += [' '.join(w[i:i + size]) for i in range(0, len(w), size)]
        ws = [S.seconds(c, sc['dialect'], sc['rate'], final=False) + .15 for c in chunks]
        t, k = l['start'], (l['end'] - l['start']) / (sum(ws) or 1)
        for c, x in zip(chunks, ws):
            yield t, t + x * k, c
            t += x * k


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, 'reconfigure'):
            s.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices='new check blind hooks pulse voice calibrate sync srt board film text'.split())
    ap.add_argument('file')
    ap.add_argument('audio', nargs='?')
    ap.add_argument('-o', '--out')
    ap.add_argument('-d', '--dialect', default='مصرية')
    ap.add_argument('--to', type=float, default=3)
    ap.add_argument('--timing', help='ملف sync ليحل الزمن الفعلي محل المقدر')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()

    def emit(text):
        if a.out:
            Path(a.out).write_text(text, encoding='utf-8')
            print('كُتب', a.out)
        else:
            print(text)

    if a.cmd == 'new':
        p = Path(a.file)
        if p.exists():
            raise ScriptError(f'{p} موجود. اختر اسماً آخر.')
        p.write_text(TEMPLATE, encoding='utf-8')
        print('كُتب', p)
        return 0
    if a.cmd == 'hooks':
        d = L.DIALECTS.get(a.dialect.lower())
        if d is None:
            raise ScriptError('لهجة غير معروفة: ' + a.dialect)
        for h in Path(a.file).read_text(encoding='utf-8-sig').splitlines():
            h = re.sub(r'^\s*([-*]|\d+[.)])\s*', '', h).strip()
            if not h:
                continue
            t = S.seconds(h, d, final=False)
            f = []
            if re.search(L.GREETING, S.bare(h), re.I):
                f.append('تحية')
            if re.search(L.SLOWOPEN, h, re.I):
                f.append('إعلان عن الفيديو')
            f += ['معلّب' for p, _ in L.STOCK if re.search(p, h, re.I)][:1]
            if t > 4.5:
                f.append('طويلة')
            print(f"{t:4.1f}ث  {h}{'   ← ' + '، '.join(f) if f else ''}")
        return 0

    sc = load(a.file)
    if a.timing:
        t = json.loads(Path(a.timing).read_text(encoding='utf-8'))
        if len(t['lines']) != len(spoken(sc)):
            raise ScriptError('ملف الأزمنة لا يطابق عدد أسطر الاسكربت. أعد sync.')
        clock(sc, [x['time'] for x in t['lines']])
        sc['total'] = t.get('audio', sc['total'])

    if a.cmd == 'check':
        r = check(sc)
        print(json.dumps(r, ensure_ascii=False, indent=1)) if a.json else show(r)
        return 1 if r['must'] else 0
    if a.cmd == 'blind':
        print(f'[توقف عند {a.to:g}ث من {sc["total"]:.0f}ث]')
        for b in sc['beats']:
            if b['start'] <= a.to and b['lines']:
                for k in ('صورة', 'شاشة'):
                    for v in b['notes'].get(k, []):
                        print(f'({k}: {v})')
        print(heard(sc, a.to))
    elif a.cmd == 'text':
        emit('\n'.join(S.TAG.sub('', l['text']).strip() for l in spoken(sc)))
    elif a.cmd == 'voice':
        emit(voice_sheet(sc))
    elif a.cmd == 'srt':
        emit(srt(sc))
    elif a.cmd == 'pulse':
        import pulse
        a.out = a.out or str(Path(a.file).with_suffix('.pulse.html'))
        emit(pulse.render(sc, check(sc)))
    elif a.cmd == 'board':
        import film
        a.out = a.out or 'board.json'
        emit(json.dumps(film.board(sc), ensure_ascii=False, indent=1))
    elif a.cmd == 'film':
        import film
        a.out = a.out or 'film.json'
        emit(json.dumps(film.build(sc), ensure_ascii=False, indent=1))
    elif a.cmd in ('calibrate', 'sync'):
        if not a.audio:
            raise ScriptError(f'اكتب: nafas.py {a.cmd} script.md voice.wav')
        if a.cmd == 'calibrate':
            x, sr = read_audio(a.audio)
            first, last, gs = gaps(x, sr)
            talk = (last - first) - sum(q - p for p, q in gs if q - p >= .15)
            syl = sum(S.syllables(l['text'], sc['dialect']) for l in spoken(sc))
            r = syl / talk
            print(f"المدة الفعلية {last - first:.1f}ث، والتقدير كان {sc['total']:.1f}ث.")
            if not 2.5 <= r <= 9:
                raise ScriptError(f'السرعة الناتجة {r:.1f} مقطع/ث غير معقولة. هل الصوت لهذا الاسكربت؟')
            print(f'سرعة هذا الصوت: {r:.2f} مقطع/ث. أضف في رأس الاسكربت:\nالمعدل: {r:.2f}')
        else:
            t, total = align(sc, a.audio)
            data = {'audio': total, 'lines': [{'time': x, 'text': l['text']} for x, l in zip(t, spoken(sc))]}
            a.out = a.out or 'timing.json'
            emit(json.dumps(data, ensure_ascii=False, indent=1))
            for x in data['lines']:
                print(f"{x['time'][0]:6.2f} → {x['time'][1]:6.2f}  {x['text'][:60]}")
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (ScriptError, FileNotFoundError) as e:
        print('خطأ:', e, file=sys.stderr)
        sys.exit(2)
