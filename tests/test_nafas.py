"""python tests/test_nafas.py   (بلا مكتبات)"""
import array
import json
import math
import random
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import nafas as N  # noqa: E402
import speech as S  # noqa: E402

EX = sorted((ROOT / 'examples').glob('*.md'))
EX = [p for p in EX if p.read_text(encoding='utf-8').lstrip().startswith('---')]


def fake_voice(sc, path, speed=1.0, seed=3):
    """صوت مصنوع: نغمة مكان الكلام وصمت مكان الوقفات، بسرعة وعشوائية معروفتين."""
    rnd, sr, a, truth = random.Random(seed), 16000, array.array('h'), []

    def tone(d):
        n = len(a)
        for i in range(int(d * sr)):
            a.append(int(9000 * math.sin((n + i) * .09) * (0.6 + .4 * math.sin(i * .003))))

    def hush(d):
        a.extend(rnd.randint(-25, 25) for _ in range(int(d * sr)))
    hush(.4)
    lines = N.spoken(sc)
    for l in lines:
        st = len(a) / sr
        ph = S.phrases(l['text'])
        for i, p in enumerate(ph):
            tone(S.syllables(p, sc['dialect']) / (sc['rate'] * speed) * rnd.uniform(.85, 1.15))
            if i < len(ph) - 1:
                hush(rnd.uniform(.15, .4))
        truth.append([st, len(a) / sr])
        hush(rnd.uniform(.4, .7))
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(a.tobytes())
    return truth


def test_examples_clean():
    assert len(EX) >= 3
    for p in EX:
        r = N.check(N.load(p))
        assert not r['must'], (p.name, r['must'])


def test_robot_caught():
    r = N.check(N.load(ROOT / 'tests/fixtures/robot.md'))
    t = ' '.join(r['must'])
    for w in ('الافتتاحية', 'لم يُجب', 'مسطح', 'مصدر', 'علاج نهائي', 'استجداء'):
        assert w in t, w


def test_syllables():
    # عدد حقيقي محسوب باليد، ونقبل خطأ ٢٠٪ في الجملة القصيرة
    for text, d, n in (('نايم تمن ساعات وصاحي تعبان', 'مصرية', 11), ('ابحث في هذه الصورة عن بيتك', 'فصحى', 13),
                       ('الساعة تلاتة الفجر', 'مصرية', 8)):
        got = S.syllables(text, d)
        assert abs(got - n) / n < .2, (text, got, n)


def test_heard_grows():
    for p in EX:
        sc = N.load(p)
        prev = ''
        for t in range(0, int(sc['total']) + 2):
            h = N.heard(sc, t)
            assert h.startswith(prev)
            prev = h
        assert len(prev.split()) == sum(len(S.TAG.sub(' ', l['text']).split()) for l in N.spoken(sc))


def test_sync_and_calibrate():
    with tempfile.TemporaryDirectory() as d:
        for p in EX:
            for speed in (.85, 1.2):
                sc = N.load(p)
                truth = fake_voice(sc, Path(d) / 'v.wav', speed)
                got, _ = N.align(sc, Path(d) / 'v.wav')
                err = max(abs(a - b) for g, t in zip(got, truth) for a, b in zip(g, t))
                assert err < .08, (p.name, speed, err)
                r = subprocess.run([sys.executable, str(ROOT / 'scripts/nafas.py'), 'calibrate', str(p), str(Path(d) / 'v.wav')],
                                   capture_output=True, text=True, encoding='utf-8')
                rate = float(r.stdout.split('المعدل:')[1])
                assert abs(rate - sc['rate'] * speed) / (sc['rate'] * speed) < .1, (rate, sc['rate'] * speed)


def test_exports():
    with tempfile.TemporaryDirectory() as d:
        for p in EX:
            sc = N.load(p)
            wav, tim = Path(d) / 'v.wav', Path(d) / 't.json'
            fake_voice(sc, wav)
            run = lambda *a: subprocess.run([sys.executable, str(ROOT / 'scripts/nafas.py'), *map(str, a)], check=True, capture_output=True)
            run('sync', p, wav, '-o', tim)
            for cmd in ('board', 'film', 'srt', 'pulse', 'voice'):
                run(cmd, p, '-o', Path(d) / cmd, '--timing', tim)
            film = json.loads((Path(d) / 'film').read_text(encoding='utf-8'))
            total = json.loads(tim.read_text(encoding='utf-8'))['audio']
            assert abs(sum(s['dur'] for s in film['scenes']) - total - .8) < .05
            for s in film['scenes']:
                assert s['dur'] > 0
                for l in s['layers']:
                    assert l['at'] >= 0 and l.get('out', s['dur']) <= s['dur'] + 1e-6 and l['at'] < l.get('out', s['dur'])
            B = json.loads((Path(d) / 'board').read_text(encoding='utf-8'))['beats']
            assert abs(sum(b['dur'] for b in B) - total - .8) < .05
            assert sum(bool(b.get('peak')) for b in B) == 1
            assert all(b['text'] and b['dur'] > 0 and 0 <= b['level'] <= 10 for b in B)
            assert '<svg' in (Path(d) / 'pulse').read_text(encoding='utf-8')


def test_bad_input():
    with tempfile.TemporaryDirectory() as d:
        for body in ('كلام بلا عنوان', '---\nاللهجة: مريخية\n---\n## أ\nنص', '## أ | سعادة_غامرة 7\nنص', ''):
            f = Path(d) / 'x.md'
            f.write_text(body, encoding='utf-8')
            r = subprocess.run([sys.executable, str(ROOT / 'scripts/nafas.py'), 'check', str(f)], capture_output=True, text=True, encoding='utf-8')
            assert r.returncode == 2 and 'خطأ' in r.stderr and 'Traceback' not in r.stderr, body


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    for k, f in list(globals().items()):
        if k.startswith('test_'):
            f()
            print('ok', k)
    print('ALL OK')
