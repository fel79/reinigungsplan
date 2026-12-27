#!/usr/bin/env python3
"""Baut Webseite und Kalenderdateien aus dem Reinigungsplan (.ods).
Aufruf: python3 bauen.py "/Pfad/Reinigungsplan 2029.ods"   (Datei mit allen Jahren)"""
import sys,re,json,zipfile,pathlib,datetime as D,xml.etree.ElementTree as E
AB=D.date(2026,12,28); HIER=pathlib.Path(__file__).parent; O=HIER/'docs'
ns=lambda q:'{urn:oasis:names:tc:opendocument:xmlns:%s:1.0}'%q
T,X,F=ns('table'),ns('text'),ns('office')
def blatt(t):
    g={}; r=0
    for row in t.iter(T+'table-row'):
        c=0
        for z in row:
            if z.tag not in(T+'table-cell',T+'covered-table-cell'): continue
            n=int(z.get(T+'number-columns-repeated','1')); s=''.join(''.join(p.itertext()) for p in z.iter(X+'p')).strip()
            if s: g[r,c]=(s,z.get(F+'date-value'))
            c+=n
        r+=int(row.get(T+'number-rows-repeated','1'))
    return g
B={t.get(T+'name'):blatt(t) for t in E.fromstring(zipfile.ZipFile(sys.argv[1]).read('content.xml')).iter(T+'table')}
namen=[v[0] for k,v in sorted(B['Namen'].items()) if k[1]==4]; W={}
for y in sorted(n for n in B if re.fullmatch(r'20\d\d',n) and int(n)>=AB.year):
    for (r,c),(s,dv) in B[y].items():
        if dv and (r,c-1) in B[y]:
            d=D.date.fromisoformat(dv[:10]); m=d-D.timedelta(d.weekday()); h=B[y][r,c-1][0]
            if h not in namen: sys.exit(f'Unbekanntes Haus {h!r} am {d}')
            if m>=AB:
                if W.setdefault(m,h)!=h: sys.exit(f'Woche {m}: {W[m]} und {h}')
w=sorted(W); assert w and w[0]==AB and all((b-a).days==7 for a,b in zip(w,w[1:])),'Luecke im Plan'
plan={h:[str(m) for m in w if W[m]==h] for h in namen}
def zeile(s):
    b=s.encode(); o=[]
    while len(b)>73:
        i=73
        while b[i]&0xC0==0x80: i-=1
        o.append(b[:i].decode()); b=b' '+b[i:]
    return '\r\n'.join(o+[b.decode()])
heute=D.date.today(); stempel=heute.strftime('%Y%m%dT000000Z'); (O/'ics').mkdir(parents=True,exist_ok=True)
for a in (O/'ics').glob('*.ics'): a.unlink()
for h,l in plan.items():
    slug=re.sub(r'\s+','-',h.lower())
    z=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Reinigungsplan//DE','CALSCALE:GREGORIAN','METHOD:PUBLISH','X-WR-CALNAME:Reinigungsplan '+h,'REFRESH-INTERVAL;VALUE=DURATION:P1D','X-PUBLISHED-TTL:P1D']
    for s in l:
        m=D.date.fromisoformat(s)
        z+=['BEGIN:VEVENT',f'UID:{s}-{slug}@reinigungsplan','DTSTAMP:'+stempel,f'DTSTART;VALUE=DATE:{m:%Y%m%d}',f'DTEND;VALUE=DATE:{m+D.timedelta(7):%Y%m%d}','SUMMARY:Reinigungswoche '+h,f'DESCRIPTION:Reinigungsplan: {h} ist an der Reihe (Montag bis Sonntag).','TRANSP:TRANSPARENT','BEGIN:VALARM','ACTION:DISPLAY',f'DESCRIPTION:Ab Montag Reinigungswoche {h}','TRIGGER:-P2DT6H','END:VALARM','END:VEVENT']
    (O/'ics'/f'{slug}.ics').write_bytes(('\r\n'.join(map(zeile,z+['END:VCALENDAR']))+'\r\n').encode())
html=(HIER/'vorlage.html').read_text().replace('__PLAN__',json.dumps(plan,ensure_ascii=False)).replace('__STAND__',heute.strftime('%d.%m.%Y'))
(O/'index.html').write_text(html); (O/'.nojekyll').write_text('')
print(len(plan),'Haeuser,',len(w),'Wochen,',w[0],'bis',w[-1]+D.timedelta(6))
