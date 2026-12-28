"""زمن الكلام: تقدير مقاطع الكلمة العربية غير المشكولة، ثم الثواني.

المعاملات انحدار خطي على نص عربي مشكول (مجموعة Tashkeela المنقحة)، وقيس الخطأ على
1253 سطراً لم تدخل في الحساب: متوسط الخطأ في عدد المقاطع 4.0% بالإعراب الكامل و5.3%
بالوقف. عدّ الكلمات وحده يخطئ 7.9% و10.2%. اللهجات لا نص مشكولاً لها هنا، فتُعامل
معاملة الوقف، وهذا تقريب لم يُقس. اضبطه على صوتك بأمر calibrate.
"""
import re

MARKS = re.compile('[\u064b-\u0652\u0670\u0640]')
AR = re.compile('[\u0621-\u064a]')
TOKEN = re.compile('[\u0621-\u0652\u0670]+|[A-Za-z\']+|[0-9٠-٩]+(?:[.,٫٬][0-9٠-٩]+)*%?')
FULL = (0.286, 0.722, -0.401, -0.185, -1.281, 0.398, -0.428)
PAUSAL = (-0.300, 0.656, -0.042, -0.080, -1.450, 0.322, -0.051)

# مقاطع في الثانية أثناء النطق نفسه، بلا الوقفات. المتوسط من قياس محادثة 65 متحدثاً عربياً (5.3).
RATES = {'هادئ': 4.6, 'متوسط': 5.3, 'سريع': 6.0, 'calm': 4.6, 'medium': 5.3, 'fast': 6.0}
PAUSES = (('…', .7), ('...', .7), ('..', .5), ('؟', .45), ('?', .45), ('!', .4), ('.', .45),
          ('؛', .3), (';', .3), (':', .3), ('،', .2), (',', .2))
TAGS = {'<short pause>': .5, '<long pause>': 1.2, '<breath>': .4, '<sigh>': .8, '<laugh>': 1.0,
        '<gasp>': .5, '<cough>': .6}
TAG = re.compile(r'<[^<>\n]{2,30}>')


def bare(w):
    return MARKS.sub('', w)


def _arabic(w, coef):
    b = bare(w)
    n = len(b)
    al = bool(re.match('(و|ف|ب|ك)?ال', b)) or b.startswith('لل')
    f = (1, n, len(re.findall('(?<!^)[اىآ]', b)), len(re.findall('(?<!^)[وي]', b)), al,
         b.endswith('ة'), n <= 2)
    return max(1.0, sum(c * float(x) for c, x in zip(coef, f)))


def _number(tok):
    """طول تقريبي لنطق الرقم: كل خانة غير صفرية كلمة من مقطعين ونصف، ومعها اسم المرتبة."""
    pct = tok.endswith('%')
    digits = re.sub('[^0-9]', '', tok.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')))
    nz = sum(d != '0' for d in digits) or 1
    groups = max(0, (len(digits) - 1) // 3)
    hundreds = sum(1 for i, d in enumerate(reversed(digits)) if i % 3 == 2 and d != '0')
    return nz * 2.5 + groups * 1.5 + hundreds * 1.5 + (4 if pct else 0)


def syllables(text, dialect='فصحى'):
    text = TAG.sub(' ', text)
    coef = FULL if dialect in ('فصحى', 'msa') else PAUSAL
    total = 0.0
    for w in TOKEN.findall(text):
        if AR.search(w):
            total += _arabic(w, coef)
        elif w[0].isalpha():
            total += max(1, len(re.findall('[aeiouy]+', re.sub('e$', '', w.lower()))))
        else:
            total += _number(w)
    return total


def pause_time(text, final=True):
    t = 0.0
    for tag in TAG.findall(text):
        t += TAGS.get(tag.lower(), .5)
    s = TAG.sub(' ', text).strip()
    while s:
        for p, d in PAUSES:
            if s.startswith(p):
                s = s[len(p):]
                if s.strip() or final:
                    t += d
                break
        else:
            s = s[1:]
    return t


def seconds(text, dialect='فصحى', rate=5.3, final=True, pause_scale=1.0):
    return syllables(text, dialect) / rate + pause_time(text, final) * pause_scale


def phrases(text):
    """يقسم السطر إلى ما يُقال في نَفَس واحد: بين علامتي وقف."""
    text = TAG.sub('|', text)
    parts = re.split(r'(?<=[.؟?!…؛،,:])\s+|(?<=\.\.)|\|', text)
    return [p.strip() for p in parts if p and re.search(r'\w', p)]


def sentences(text):
    text = TAG.sub(' ', text)
    parts = re.split(r'(?<=[.؟?!…])\s+', text)
    return [p.strip() for p in parts if re.search(r'\w', p)]


def words(text):
    return TOKEN.findall(TAG.sub(' ', text))
