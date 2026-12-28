"""الجسر إلى مهارة Nuqta Motion.

board: لوحة لمخرج Nuqta 3. كل نبضة بشعورها وشدتها ومدتها وصورتها، والمخرج يختار لها مشهداً.
build: هيكل متحرك بالكلام وحده، لمراجعة الأزمنة على الشاشة. ليس فيلماً.
"""
import re

import lexicon as L

VERTICAL = re.compile('ريلز|reel|تيك|tiktok|شورتس|short|سناب|snap|ستوري|story', re.I)
# (لون أعلى، لون أسفل، لون الإبراز) حسب حرارة الشعور
MOOD = {
    'دهشة': ('#2a1a4a', '#0e0b1e', '#ffc857'), 'انبهار': ('#10254a', '#070d1c', '#ffd98a'), 'حماس': ('#4a1d12', '#1a0b08', '#ffb03a'),
    'توتر': ('#1c2130', '#0a0c12', '#ff7a59'), 'خوف': ('#171c26', '#07090d', '#ff6b5e'), 'غضب': ('#3b1212', '#120606', '#ff8a5c'),
    'فضول': ('#123238', '#081518', '#6fe0d2'), 'حيرة': ('#1b2a3a', '#0a1119', '#8fd0ff'), 'إحراج': ('#33222f', '#130c12', '#ffb3c7'),
    'حزن': ('#1a2333', '#0a0e16', '#a9c1e8'), 'حنين': ('#3a2a1c', '#150f0a', '#ffcf9a'), 'تعاطف': ('#2b2a3a', '#100f17', '#d9c2ff'),
    'ارتياح': ('#14392f', '#081812', '#9fe8bf'), 'أمل': ('#1e3a40', '#0b181b', '#ffe08a'), 'فخر': ('#3a3214', '#151206', '#ffe07a'),
    'مرح': ('#16383a', '#0a1819', '#ffd35c'), 'هدوء': ('#16222b', '#090f13', '#bcd6e2'), 'يقين': ('#122b36', '#081319', '#8be0e8'),
}
DEFAULT = ('#16262b', '#091013', '#7fd8d0')


def plain(t):
    return ' '.join(re.findall(r'\w+', re.sub('[\u064b-\u0652\u0640]', '', t)))


def shape(sc):
    m = re.match(r'\s*(\d+)\s*[x×]\s*(\d+)', sc['meta'].get('المقاس', ''))
    size = [int(m[1]), int(m[2])] if m else ([1080, 1920] if VERTICAL.search(sc['meta'].get('المنصة', '')) else [1920, 1080])
    return size


def board(sc):
    from nafas import captions
    beats = [b for b in sc['beats'] if b['lines']]
    caps = list(captions(sc))
    out = []
    top = max(range(len(beats)), key=lambda i: (beats[i]['level'] if beats[i]['level'] is not None else 5, i))
    for i, b in enumerate(beats):
        t0 = 0.0 if i == 0 else b['start']
        t1 = beats[i + 1]['start'] if i + 1 < len(beats) else sc['total'] + .8
        mine = [c for c in caps if t0 - 1e-6 <= c[0] < t1 - 1e-6]
        said = [re.sub(r'[.،:؛…]+$', '', c[2]) for c in mine]
        scr = b['notes'].get('شاشة')
        x = {'name': b['name'], 'text': list(scr) if scr else said[:1], 'feel': b['emotion'] or '', 'verb': '',
             'level': b['level'] if b['level'] is not None else 5, 'dur': round(t1 - t0, 3)}
        if i == top:
            x['peak'] = True
        if b['notes'].get('صورة'):
            x['visual'] = ' / '.join(b['notes']['صورة'])
        x['said'] = [[round(c[0] - t0, 2), t] for c, t in zip(mine, said)]
        out.append(x)
    return {'title': sc['meta'].get('العنوان') or sc['meta'].get('الموضوع') or '', 'strategy': '', 'size': shape(sc), 'fps': 30, 'beats': out}


def build(sc):
    from nafas import captions
    size = shape(sc)
    tall = size[1] > size[0]
    unit = min(size) / 9
    wide = size[0] / unit - 1.4
    beats = [b for b in sc['beats'] if b['lines']]
    caps = list(captions(sc))
    scenes = []
    for i, b in enumerate(beats):
        t0 = 0.0 if i == 0 else b['start']
        t1 = beats[i + 1]['start'] if i + 1 < len(beats) else sc['total'] + .8
        top, low, acc = MOOD.get(b['emotion'], DEFAULT)
        level = b['level'] if b['level'] is not None else 5
        dur = round(t1 - t0, 3)
        layers = []
        mine = [c for c in caps if t0 - 1e-6 <= c[0] < t1 - 1e-6]
        scr = b['notes'].get('شاشة')
        if scr:
            # كلمة الشاشة لا تسبق نطقها: إن قيلت في النبضة ظهرت معها، وإلا فمن البداية
            key = plain(scr[0])
            hit = next((c for c in mine if key and key in plain(c[2])), None)
            show = round(hit[0] - t0, 3) if hit else .1
            mine = [c for c in mine if plain(c[2]) != key]
            layers.append({'type': 'text', 'text': scr[0], 'size': 1.5 if tall else 1.7, 'weight': 800, 'color': acc, 'space': 'screen',
                           'max_width': round(wide, 2), 'pos': [0, -2.6 if tall else -1.4], 'at': show, 'enter': 'pop', 'enter_dur': .35, 'glow': .2})
        for a, z, txt in mine:
            layers.append({'type': 'text', 'text': re.sub(r'[.،:؛…]+$', '', txt), 'size': .95 if level < 8 else 1.2, 'weight': 700, 'space': 'screen', 'align': 'center',
                           'max_width': round(wide, 2), 'pos': [0, 1.2 if tall else 1.6], 'color': '#ffffff',
                           'at': round(a - t0, 3), 'out': round(min(z - t0, dur), 3), 'enter': 'up', 'enter_dur': .22, 'exit': 'fade', 'exit_dur': .1})
        scene = {'dur': dur, 'name': b['name'], 'wall': {'name': 'gradient', 'color': top, 'color2': low},
                 'camera': {'moves': [{'move': 'push', 'to': round(16 - level * .25, 2), 'at': 0, 'dur': dur}]}, 'layers': layers}
        if b['notes'].get('صورة'):
            scene['visual_todo'] = ' / '.join(b['notes']['صورة'])
        scenes.append(scene)
    return {'size': size, 'fps': 30, 'style': 'cinema', 'fade_out': .5, 'scenes': scenes}
