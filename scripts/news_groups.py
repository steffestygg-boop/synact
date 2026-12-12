"""Group syndicated coverage and keep the sources for each event."""
from datetime import date
import re
from urllib.parse import urlsplit

# Curated matches for headlines that describe the same event in different words.
STORIES = (
    (r'2026-11-(30)|2026-12-01', r'söderström|kliver av styrelsen|valberedning presenterar.*styrelse|nomination committee presents proposal', 'Cerenos vd avböjer omval till styrelsen – Joakim Söderström föreslås som ordförande'),
    (r'2026-11-27', r'anders svensson.*(?:ordförande|chairman)|tillförordnad styrelseordförande', 'Anders Svensson blir tillförordnad ordförande i Cereno'),
    (r'2026-11-1[67]', r'johan eriksson|styrelseledamot avgår på egen begäran', 'Johan Eriksson lämnar Cerenos styrelse'),
    (r'2026-11-1[78]', r'styrelseordförande(?:n)? (?:avgår|lämnar)', 'Cerenos styrelseordförande avgår'),
    (r'2026-11-12', r'företrädesemission.*400|units för cirka 400', 'Cereno planerar företrädesemission om cirka 400 Mkr'),
    (r'2026-11-13', r'handeln återuppt|handelsstopp hävs|förtydligar handelsstopp|förtydligande kring handelsstopp', 'Cereno förtydligar handelsstoppet'),
    (r'2026-11-18', r'(?:synact|pharma ab).*(?:valberedning|nomination committee)|(?:valberedning|nomination committee).*(?:synact|pharma ab)', 'SynAct utser valberedning inför årsstämman 2027'),
    (r'2026-11-18', r'fenja|resterande 50 miljoner', 'SynAct påkallar resterande 50 Mkr från Fenja'),
    (r'2026-11-16', r'sten sörensen.*synact.*styrelse', 'Sten Sörensen lämnar SynActs styrelse'),
    (r'2026-11-13', r'patent.*(?:resomelagon|tablett)|notice of allowance', 'SynAct får amerikanskt patentbesked för resomelagontabletten'),
    (r'2026-11-03', r'bioval', 'BioVal börjar bevaka SynAct'),
    (r'2026-11-0[34]', r'synact.*(?:42,4|delårsrapport|interim results)', 'SynAct publicerar delårsrapport för tredje kvartalet'),
    (r'2026-10-(27|29)', r'hipolabor|dengue drug deal|first commercial partnership|brasilienavtal', 'SynAct och Hipolabor ingår partnerskap om dengue'),
    (r'2026-11-27', r'toppgaranti.*to2|top guarantee.*to2', 'Isofol får toppgaranti på 16,5 Mkr för TO2'),
    (r'2026-11-26', r'lonza', 'Isofol och Lonza utvärderar ny formulering vid cerebral folatbrist'),
    (r'2026-11-24', r'teckningsåtag|solasias avsikt|subscription commitments', 'Isofol redovisar ägarnas åtaganden och Solasias avsikt för TO2'),
    (r'2026-11-1[36]', r'to2.*0,95|lösenpris.*0,95|spikat lösenpris för teckningsoptioner', 'Isofol fastställer lösenpriset för TO2 till 0,95 kr'),
    (r'2026-11-1[56]', r'abg.*2,10', 'ABG höjer sitt riskjusterade värde för Isofol till 2,10 kr'),
    (r'2026-11-1[23]', r'isofol.*(?:98,1|q3: fas ii|publicerar delårsrapport|publishes interim report)', 'Isofol publicerar delårsrapport för tredje kvartalet'),
)

SWEDISH = set('av att blev den det en ett för från har i med och om på som till utser avgår föreslås lämnar lämnar styrelse ordförande meddelar publicerar delårsrapport nyttjande uppdatering inleder innehavare tillförs'.split())
ENGLISH = set('the an at for of with to in from and on has will is by announces presents receives appoints resigns phase interim report quarter chairman committee board first collaboration results shares study data financial meeting exercise warrants shareholder agreement deal strategic updates signs publishes'.split())


def language(title, url=''):
    path = urlsplit(url).path
    if path.startswith('/en/'):
        return 'en'
    if path.startswith('/sv/'):
        return 'sv'
    words = set(re.findall(r"[^\W\d_]+", title.casefold()))
    sv, en = len(words & SWEDISH), len(words & ENGLISH)
    if sv == en:
        return ''
    return 'sv' if sv > en else 'en'


def link_key(url):
    p = urlsplit(url)
    return (p.netloc.lower().removeprefix('www.'), p.path.rstrip('/').removesuffix('.iframe'), p.query)


def links(item):
    result = {}
    primary = dict(url=item['url'], title=item['title'], source=item.get('source', ''))
    for entry in [primary, *item.get('sources', []), dict(url=item.get('additional_source_url'))]:
        url = entry.get('url') or ''
        if not url.startswith('https://'):
            continue
        key = link_key(url)
        previous = result.get(key, {})
        result[key] = {**previous, **entry, 'url': previous.get('url', url)}
    return list(result.values())


def headline(title):
    title = re.split(r'\s+-\s+(?:mfn|biostock|di|börsvärlden|inderes\.se)\s*$', title, flags=re.I)[0]
    return ' '.join(re.findall(r'\w+', title.casefold()))


def headline_forms(item):
    complete = set(item.get('match_titles', []))
    truncated = set()
    for title in [item['title'], *(ref.get('title', '') for ref in links(item))]:
        clip = re.fullmatch(r'(.*?)(?:\.{3,}|…)(?:\s+[-–—]\s+.+)?\s*', title)
        if clip:
            truncated.add(headline(clip[1]))
        else:
            complete.add(headline(title))
    return complete - truncated - {''}, truncated


def group_news(items):
    articles = [(item, date.fromisoformat(item['date']), *headline_forms(item))
                for item in items]
    groups = []
    for item, day, complete, truncated in articles:
        urls = {link_key(x['url']) for x in links(item)
                if len(urlsplit(x['url']).path.strip('/')) > 16}
        fingerprints = set(complete)
        # RSS can clip a headline mid-word. Require one unambiguous full headline
        # nearby, including the original titles carried by an edited news card.
        for prefix in truncated:
            if len(prefix) < 40:
                continue
            candidates = {title for _, other_day, titles, _ in articles
                          if abs((day - other_day).days) <= 3
                          for title in titles
                          if len(title) > len(prefix) and title.startswith(prefix)}
            if len(candidates) == 1:
                fingerprints.update(candidates)
        story = next((name for dates, pattern, name in STORIES
                      if re.fullmatch(dates, item['date']) and
                      (item['title'] == name or re.search(pattern, item['title'], re.I))), '')
        matches = [g for g in groups if (story and story == g['story']) or (
            not (story and g['story'] and story != g['story']) and
            abs((day - g['day']).days) <= 3 and
            (urls & g['urls'] or any(a == b or (min(len(a), len(b)) >= 40 and
             (a.startswith(b + ' ') or b.startswith(a + ' ')))
             for a in fingerprints for b in g['titles'])))]
        target = dict(day=day, story=story, rows=[item], titles=fingerprints, urls=urls)
        for group in matches:
            target['rows'].extend(group['rows'])
            target['titles'].update(group['titles'])
            target['urls'].update(group['urls'])
            target['story'] = target['story'] or group['story']
            target['day'] = min(target['day'], group['day'])
            groups.remove(group)
        groups.append(target)

    result = []
    for group in groups:
        rows = sorted(group['rows'], key=lambda x: (
            bool(x.get('summary') and (x.get('editorial_verified') or x.get('verified'))),
            language(x['title'], x['url']) == 'sv', x.get('editorial_verified', False),
            x.get('verified', False), bool(x.get('summary')), x.get('origin') == 'bolagsflöde'), reverse=True)
        lead = dict(next((row for row in rows if row.get('_included')), rows[0]))
        if language(lead['title'], lead['url']) == 'en':
            swedish = next((row for row in rows if language(row['title'], row['url']) == 'sv'), None)
            if swedish:
                lead['title'] = swedish['title']
        refs = {}
        for row in rows:
            for ref in links(row):
                key = link_key(ref['url'])
                if key not in refs or (not refs[key].get('title') and ref.get('title')):
                    refs[key] = ref
        for ref in refs.values():
            ref['language'] = ref.get('language') or language(ref.get('title', ''), ref['url'])
        has_swedish = group['story'] or any(x['language'] == 'sv' for x in refs.values())
        sources = [x for x in refs.values() if not (has_swedish and x['language'] == 'en')]
        if not sources:
            sources = list(refs.values())
        # A direct article replaces the Google News copy from that publisher.
        def publisher(ref):
            host = link_key(ref['url'])[0]
            name = ref.get('source', '').casefold().split(' · ')[0]
            if host == 'di.se' or name in ('di', 'dagens industri'):
                return 'di'
            return (name if host == 'news.google.com' else host).removesuffix('.se')
        direct = {publisher(x) for x in sources if link_key(x['url'])[0] != 'news.google.com'}
        lead['sources'] = [x for x in sources if link_key(x['url'])[0] != 'news.google.com'
                           or publisher(x) not in direct]
        if link_key(lead['url']) not in {link_key(x['url']) for x in lead['sources']}:
            lead['url'] = lead['sources'][0]['url']
            lead['source'] = lead['sources'][0].get('source', lead.get('source', ''))
        lead.pop('additional_source_url', None)
        if 'key_facts' in lead:
            lead['key_facts'] = list(dict.fromkeys(fact for row in rows for fact in row.get('key_facts', [])))
        lead['title'] = group['story'] or lead['title']
        lead['match_titles'] = sorted(group['titles'] | {headline(lead['title'])})
        lead['date'] = group['day'].isoformat()
        if any(row.get('_included') for row in rows):
            lead['_included'] = True
        result.append(lead)
    return sorted(result, key=lambda x: x['date'], reverse=True)

def group_with_sources(items, other_view):
    included = [dict(item, _included=True) for item in items]
    return [dict((k, v) for k, v in row.items() if k != '_included')
            for row in group_news(included + list(other_view)) if row.get('_included')]
