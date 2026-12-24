"""Match finished games to beIN SPORTS highlight videos by their Arabic titles."""
import re

# other spellings the channel may use
ALT = {'رايو فاليكانو': ['رايو'], 'إنتر ميلان': ['إنتر'], 'تشيلسي': ['تشيلسي'], 'باير ليفركوزن': ['ليفركوزن'],
       'بايرن ميونخ': ['بايرن'], 'مونشنغلادباخ': ['غلادباخ'], 'نوتنغهام فورست': ['نوتنغهام', 'نوتينغهام'],
       'فيردر بريمن': ['بريمن'], 'باريس سان جيرمان': ['باريس'], 'إنكلترا': ['إنجلترا'], 'أمريكا': ['الولايات المتحدة'],
       'سيلتا فيغو': ['سيلتا'], 'أتلتيكو مدريد': ['أتلتيكو'], 'إشبيلية': ['أشبيلية'], 'راسينغ سانتاندير': ['سانتاندير'],
       'كوينز بارك رينجرز': ['كوينز بارك'], 'وولفرهامبتون': ['ولفرهامبتون', 'وولفز']}


def skel(t):
    # ignore hamza forms, long vowels and spaces: تشيلسي == تشلسي, بلباو == بيلباو
    t = t.translate(str.maketrans('أإآةىگ', 'اااهيغ'))
    return re.sub('[اوي\\s‫‬-]', '', t)


def link(matches, videos):
    """videos: (id, title, publishedAt), newest first."""
    heads = [(v, skel(title.split('|')[0]), at) for v, title, at in videos if title.lstrip('‫ ').startswith('ملخص')]
    for m in matches:
        names = [[skel(n) for n in [m[k]] + ALT.get(m[k], [])] for k in ('home', 'away')]
        for v, head, at in heads:
            day = lambda s: s[:10]
            if day(at) < day(m['utc']) or _days(m['utc'], at) > 3:
                continue
            if all(any(n in head for n in side) for side in names):
                m['yt'] = m['bein'] = v
                break


def _days(a, b):
    import datetime as dt
    d = lambda s: dt.date.fromisoformat(s[:10])
    return (d(b) - d(a)).days
