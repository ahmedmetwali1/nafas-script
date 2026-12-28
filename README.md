<div dir="rtl">

# Nafas · نَفَس

### اسكربت يُسمع، ويُحَس، ويُكمَّل

مهارة لوكلاء الذكاء الاصطناعي تكتب اسكربتات الفيديو بصوت بشري: خطاف، ومنحنى مشاعر، وأسئلة تُبقي المشاهد، وخاتمة يُرد عليها. بالمصرية والسعودية والشامية والفصحى والإنجليزية. ثم تقيس زمن الكلام، وتجهّزه للصوت والصورة.

</div>

![version](https://img.shields.io/badge/version-1.1.0-0b7a75) ![test](https://github.com/ahmedmetwali1/nafas-script/actions/workflows/test.yml/badge.svg) ![license](https://img.shields.io/badge/license-MIT-10201f)

![pulse](docs/pulse.png)

<div dir="rtl">

**نبض الاسكربت.** المنحنى هو المشاعر كما خططها الكاتب، والأشرطة الملونة هي الأسئلة التي ينتظر المشاهد إجابتها، والرمادية هي الأنفاس. بنظرة واحدة ترى أين يهدأ النص وأين يختنق.

**لماذا «نَفَس»؟** هو النَّفَس الذي نقيس به الكلام، والنَّفْس التي نكتب لها، و«الأكل ده فيه نَفَس».

## من الكلمة إلى الشاشة

</div>

![film](docs/bait.gif)

<div dir="rtl">

«أين بيتك؟»: الاسكربت في [`examples/noqta-zarqaa.md`](examples/noqta-zarqaa.md)، وأزمنة المشاهد خرجت منه، ورُسم بمهارة [Nuqta Motion](https://github.com/ahmedmetwali1/nuqta-motion). [شاهد الفيلم](docs/bait.mp4) (صامت، ينتظر صوتك) · [ملفه](examples/noqta-film/film.json)

## قبل وبعد

| نص آلي | بعد نَفَس |
| --- | --- |
| أهلاً بكم في قناتنا، في هذا الفيديو سوف نتحدث عن موضوع في غاية الأهمية وهو النوم الصحي… | نمت بدري. وصحيت.. كأنك ما نمتش. |
| أثبتت الدراسات أن 87% من الناس لا ينامون جيداً | طيب، قبل ما تطفي النور.. آخر حاجة عينك شافتها كانت إيه؟ |
| لا تنسوا الاشتراك واضغطوا لايك وقولولي رأيكم | إيه أغرب حاجة صحيت تفكر فيها الساعة أربعة الصبح؟ |

[الخطوات كاملة](examples/before-after.md)، ومنها أن «٨٧٪» حُذفت لأنها بلا مصدر.

## التثبيت

تحتاج إلى Python 3.9 أو أحدث، بلا أي مكتبات إضافية. وإن لم يستطع وكيلك تشغيل Python فالمنهج يعمل وحده.

</div>

```bash
# Antigravity: inside your project
git clone https://github.com/ahmedmetwali1/nafas-script .agents/skills/nafas-script

# Claude Code: inside your project
git clone https://github.com/ahmedmetwali1/nafas-script .claude/skills/nafas-script
```

<div dir="rtl">

- **في Manus:** أضف مهارة ثم استوردها من رابط GitHub.
- **أي وكيل آخر:** ضع المجلد في مشروعك وقل له: «اقرأ nafas-script/SKILL.md واستخدمها».

ثم اطلب: «اكتب ريلز مصري ٤٥ ثانية عن تأجيل المذاكرة»، «النص ده شكله ذكاء اصطناعي، صلّحه»، «هات عشر افتتاحيات لإعلان محل عطور»، «الناس بتسيب الفيديو عند الثانية ٨، ليه؟».

## ما الذي فيها

| | |
| --- | --- |
| **الثواني الخمس الأولى** | خريطة لكل نصف ثانية، و٢٤ عائلة خطاف، وثلاث طبقات: صوت وصورة ونص |
| **المشاعر** | ١٨ شعوراً: ما يسببه، وكيف تُكتب جملته، وكيف يُؤدى، وما يُفسده. و٨ منحنيات |
| **المشاهد** | بطاقة شخص واحد، وما يدور في رأسه ثانية بثانية، ولماذا يعلّق أو يشارك أو يحفظ |
| **الصوت البشري** | علاج ستة أسباب للنص الآلي، وفروق اللهجات، وبصمة أسلوبك أنت |
| **الخاتمة** | سلّم الأسئلة من «إيه رأيكم» إلى سؤال الذكرى، بلا استجداء |
| **المشاهدة العمياء** | الوكيل يقرأ أول ٣ ثوانٍ فقط ويقرر كمشاهد: يبقى أم يمشي؟ |
| **الأدلة** | كل قاعدة ومعها مصدرها ودرجة قوتها، وشائعات لا تكررها |
| **الأنواع** | تعليمي، إعلان، وثائقي، قصة، ديني، كوميدي، أطفال، خبر، مقابلة، وغيرها |

## الأوامر

</div>

```bash
python scripts/nafas.py check s.md                 # timing, rhythm, dialect leaks, open questions, claims, bait
python scripts/nafas.py blind s.md --to 3          # only what a viewer has heard by second 3
python scripts/nafas.py pulse s.md                 # the picture above
python scripts/nafas.py voice s.md -o voice.md     # sheet for Google AI Studio
python scripts/nafas.py sync  s.md voice.wav       # real timing of every line
python scripts/nafas.py board s.md --timing timing.json -o board.json  # feelings, levels and timings for the Nuqta Motion director
```

<div dir="rtl">

## ما قسناه، وما لم نقسه

- **زمن الكلام:** تقدير المقاطع من نص غير مشكول، بمتوسط خطأ ٤–٥٪ على ١٢٥٣ سطراً فصيحاً لم تدخل في المعايرة (عدّ الكلمات يخطئ ٨–١٠٪). للهجات تقريب لم يُقس، وأمر `calibrate` يضبطه على صوتك.
- **مزامنة الصوت:** ١٠٠٨ من ١٠٠٨ سطراً ضمن عُشر ثانية، على صوت **تجريبي مصنوع** لا على تسجيل بشري. راجع الأزمنة المطبوعة.
- **العبارات المعلّبة:** صفر إنذار كاذب على ٢٥٠٠ سطر عربي بشري، أغلبها نصوص تراثية.
- **الانتشار:** لا نتنبأ به. النص وحده لا يكفي لذلك، [وهذا سببه](references/evidence.md).

## مصادر الإلهام

[CREDITS.md](CREDITS.md). النصوص هنا كُتبت من جديد، ولم تُنسخ من أي مهارة.

</div>

## English

**Nafas** (Arabic for *breath*, one vowel away from *psyche*) is an agent skill for writing video scripts that sound like a person: a five-second opening, an emotion curve, open questions that hold attention, and an ending people answer. It works in Egyptian, Saudi, Levantine and Standard Arabic, and in English.

- **Method** in [`SKILL.md`](SKILL.md) and `references/`. The guide is in Arabic; any capable agent can apply it in any language, and answers in the user's.
- **Tool** in `scripts/nafas.py`: standard library only. Times undiacritized Arabic by syllables, flags formal-Arabic leaks inside dialect, unsourced claims, unanswered questions, flat emotion and engagement bait, and exports to Google AI Studio voice, SRT and [Nuqta Motion](https://github.com/ahmedmetwali1/nuqta-motion).
- **Evidence** in [`references/evidence.md`](references/evidence.md): every rule carries its source and a strength grade.
- It does not predict views, and says so.

MIT © ahmedmetwali1
