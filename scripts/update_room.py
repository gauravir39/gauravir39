"""Generate an animated, self-contained GitHub profile banner. Python 3 + Pillow."""
import os, json, random, math, sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

USER = 'gauravir39'
CITY = 'Bengaluru'  # selected display city, not a live location tracker
LAT, LON = 12.97, 77.59
TZ = ZoneInfo('Asia/Kolkata')
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'coding-room.gif'
TOKEN = os.getenv('GITHUB_TOKEN', '')
API = 'https://api.github.com'
COLORS = ['#bda3ff', '#f7bf82', '#81d6c4', '#e99fc9', '#86aef9']


def fetch(url, github=False):
    headers = {'User-Agent': 'cozy-profile-banner/1.0'}
    if github:
        headers['Accept'] = 'application/vnd.github+json'
        headers['X-GitHub-Api-Version'] = '2022-11-28'
        if TOKEN:
            headers['Authorization'] = f'Bearer {TOKEN}'
    try:
        with urlopen(Request(url, headers=headers), timeout=15) as response:
            return json.load(response)
    except HTTPError as e:
        if github and TOKEN and e.code in (403, 404):
            headers.pop('Authorization', None)
            with urlopen(Request(url, headers=headers), timeout=15) as response:
                return json.load(response)
        raise


def collect():
    data = dict(weather='Weather unavailable', kind='unknown', day=False,
                commits=[], languages=[], activity_note='GitHub data unavailable',
                language_note='GitHub data unavailable', updated=datetime.now(TZ).strftime('%d %b, %H:%M IST'))
    try:
        url = 'https://api.open-meteo.com/v1/forecast?' + urlencode(dict(
            latitude=LAT, longitude=LON, current='temperature_2m,weather_code,is_day', timezone='Asia/Kolkata'))
        w = fetch(url)['current']; code = w['weather_code']
        kind, desc = ('clear','Clear') if code == 0 else ('cloud','Partly cloudy') if code in (1,2) else ('cloud','Overcast') if code == 3 else ('fog','Fog') if code in (45,48) else ('snow','Snow') if code in (71,73,75,77,85,86) else ('rain','Thunderstorms') if code >= 95 else ('rain','Rain / showers') if code in (51,53,55,56,57,61,63,65,66,67,80,81,82) else ('unknown','Unknown')
        data.update(weather=f"{round(w['temperature_2m'])}°C  /  {desc}", kind=kind, day=bool(w['is_day']))
    except Exception as e:
        print('Weather request failed:', type(e).__name__)
    try:
        repos = fetch(f'{API}/users/{USER}/repos?per_page=100&sort=pushed&direction=desc&type=owner', True)
        repos = [r for r in repos if not r['fork'] and not r.get('private') and r['name'].lower() != USER.lower()]
    except Exception as e:
        print('Repository request failed:', type(e).__name__)
        return data
    counts = Counter(); lang_ok = 0; commit_ok = 0; commits = []
    for repo in repos[:25]:
        try:
            counts.update(fetch(repo['languages_url'], True)); lang_ok += 1
        except Exception as e:
            print('Languages unavailable for', repo['name'], type(e).__name__)
    for repo in repos[:8]:
        try:
            url = f"{repo['url']}/commits?" + urlencode(dict(author=USER, per_page=4))
            for c in fetch(url, True):
                detail = c['commit']
                commits.append((detail['committer']['date'], repo['name'], detail['message'].splitlines()[0] if detail['message'] else '(no message)'))
            commit_ok += 1
        except HTTPError as e:
            if e.code == 409: commit_ok += 1  # empty repository
            else: print('Commits unavailable for', repo['name'], e.code)
        except Exception as e:
            print('Commits unavailable for', repo['name'], type(e).__name__)
    total = sum(counts.values())
    data['languages'] = [(name, 100*n/total) for name,n in counts.most_common(4)] if total else []
    data['commits'] = sorted(commits, reverse=True)[:3]
    data['activity_note'] = f'{commit_ok}/{min(len(repos),8)} recent public repos checked'
    data['language_note'] = f'By bytes / {lang_ok}/{min(len(repos),25)} public repos checked'
    return data


def font(size, bold=False):
    file = 'DejaVuSansMono-Bold.ttf' if bold else 'DejaVuSansMono.ttf'
    return ImageFont.truetype(file, size)


def fit(draw, s, max_width, f):
    s = ' '.join(str(s).split())
    if draw.textlength(s, font=f) <= max_width: return s
    while s and draw.textlength(s + '…', font=f) > max_width: s = s[:-1]
    return s + '…'


def pixel_room(frame, data):
    """Draw original low-resolution art; scale using nearest-neighbor for crisp pixels."""
    im = Image.new('RGB', (300, 230), '#241a39'); d = ImageDraw.Draw(im)
    def r(x,y,w,h,c): d.rectangle((x,y,x+w-1,y+h-1), fill=c)
    def p(points,c): d.polygon(points,fill=c)
    def line(points,c,w=1): d.line(points,fill=c,width=w)
    def ell(x,y,w,h,c): d.ellipse((x,y,x+w-1,y+h-1),fill=c)
    # wall, timber floor and soft ambient lighting
    for y in range(183):
        v = int(8*y/183); r(0,y,300,1,(33+v,24+v,52+v))
    r(0,183,300,47,'#35253e'); r(0,183,300,3,'#76506a')
    for y in range(191,230,10): line([(0,y),(299,y)],'#49344c')
    for x in range(0,300,47): line([(x,184),(x-25,229)],'#49344c')
    # window and skyline
    r(57,16,176,119,'#181225'); r(61,20,168,111,'#7b537c'); r(65,24,160,103,'#292953')
    day=data['day']; sky1=(100,122,167) if day else (27,29,62); sky2=(215,159,179) if day else (108,73,127)
    for y in range(25,126):
        t=(y-25)/101; r(66,y,158,1,tuple(int(a*(1-t)+b*t) for a,b in zip(sky1,sky2)))
    rng=random.Random(39)
    if data['kind'] in ('clear','unknown') or not day:
        if day: ell(181,33,20,20,'#f9d59a')
        else:
            ell(182,32,20,20,'#f5e5c6'); ell(189,28,18,18,'#292d49')
        if not day:
            for i in range(28):
                x,y=rng.randrange(70,221),rng.randrange(29,78); c='#e5d8ff' if (frame+i)%7<3 else '#8b82b5'; r(x,y,1+(i%9==0),1,c)
    if data['kind'] in ('cloud','rain','fog','snow'):
        for i,(x,y) in enumerate([(80,40),(147,53),(187,65)]):
            x += int(3*math.sin(frame*math.tau/20+i)); col='#9f9abb' if day else '#575575'; ell(x,y,25,9,col); ell(x+8,y-4,13,12,col)
    for x in range(68,223,11):
        h=rng.randrange(13,47); w=rng.randrange(7,12); c=rng.choice(['#282444','#343050','#3c3257']); r(x,126-h,w,h,c)
        for yy in range(130-h,124,6):
            for xx in range(x+2,x+w-1,4):
                if rng.random()<.58: r(xx,yy,2,2,'#e2a786' if day else '#bda1dc')
    if data['kind'] in ('rain','snow'):
        for i in range(32):
            x=68+(i*37)%153; y=27+(i*17+frame*4)%94
            if data['kind']=='rain': line([(x,y),(x-2,y+4)],'#a8b1d6')
            else: r(x,y,2,2,'#eee4ff')
    r(142,23,5,105,'#765579'); r(65,76,160,3,'#765579'); r(56,131,178,5,'#a8798b'); r(60,136,170,3,'#49304d')
    # hanging vines, shelf and books
    r(6,34,44,4,'#9b6871'); r(8,38,40,3,'#4f304b')
    for i,c in enumerate(['#b782a5','#7566ad','#d6a67d','#718c94','#b685b4']):
        h=13+i%3*3; r(10+i*7,34-h,5,h,c); r(11+i*7,34-h+3,3,1,'#e6c3ae')
    r(250,29,43,4,'#9b6871'); r(253,33,37,3,'#51354e'); r(257,17,9,12,'#c389a5'); r(268,13,7,16,'#7e6ca8'); r(276,19,5,10,'#dbad82')
    r(27,4,21,10,'#b77a77'); r(25,3,25,3,'#d69b86'); r(30,13,15,2,'#825169')
    for i in range(17):
        y=13+i*4; x=37+int(6*math.sin(i*.8)); line([(x,y),(x+2,y+5)],'#64806a',2); ell(x-5,y,7,4,'#729779'); ell(x+2,y+2,6,4,'#91af7e')
    # framed star print and ambient lamp
    r(255,49,31,31,'#aa7189'); r(258,52,25,25,'#352647'); p([(270,56),(273,64),(281,65),(275,69),(277,75),(270,71),(264,75),(265,68),(260,65),(267,64)],'#f0c582')
    # floor plant
    r(10,190,26,23,'#8b5b6e'); r(7,188,32,5,'#c28a83'); r(13,211,20,3,'#5d3c56')
    for x,y in [(5,163),(14,151),(29,153),(38,165),(8,178),(37,179)]:
        line([(23,189),(x,y)],'#678777',2); ell(x-4,y-3,12,7,'#6b977e'); ell(x-2,y-4,8,5,'#91b494')
    # desk, legs, rug
    ell(72,204,204,22,'#62415e'); ell(85,208,174,14,'#75506e'); r(60,161,226,7,'#c38e86'); r(60,168,226,5,'#714859'); r(67,173,8,42,'#583a52'); r(270,173,8,42,'#583a52'); r(75,177,33,29,'#6d465a'); r(78,179,27,2,'#9e6e77'); r(78,189,27,2,'#9e6e77')
    # warm desk lamp: halo and shade
    for i in range(5):
        # stylized light rays instead of bright flashing
        line([(83,126),(72+i*7,151)],['#69445a','#815364','#8b5968','#815364','#69445a'][i])
    r(72,156,28,4,'#73506b'); line([(86,156),(91,111),(78,105)],'#a9798b',3); p([(68,107),(84,107),(91,126),(61,126)],'#e5b77c'); r(62,126,29,2,'#ffe0a0')
    # monitors, code, blinking cursor and desk stand
    for x,y,w,h in [(139,90,75,58),(220,100,49,47)]:
        r(x-3,y-3,w+6,h+6,'#171223'); r(x,y,w,h,'#665077'); r(x+3,y+3,w-6,h-6,'#222942'); r(x+5,y+5,w-10,5,'#41425e'); r(x+6,y+6,2,2,'#e59cb8'); r(x+10,y+6,2,2,'#e4c38d'); r(x+14,y+6,2,2,'#93c4b0')
        for i in range(7 if w>60 else 5):
            yy=y+15+i*5; xx=x+7+(i%3)*3; r(xx,yy,5+(i*7)%12,2,['#bfa6f5','#7fcbc4','#edb58c'][i%3]); r(xx+19,yy,min(w-29,8+(i*11)%21),2,'#697aa1')
        if frame%10<5: r(x+8,y+h-7,5,2,'#e9d6ff')
        r(x+w//2-3,y+h+3,6,10,'#51405e'); r(x+w//2-14,y+h+12,28,3,'#745671')
    # keyboard and mug, steam
    r(166,154,49,6,'#30263e');
    for x in range(169,212,5): r(x,155,3,2,'#b7a0d7')
    r(237,151,12,10,'#d1a0bd'); r(239,150,8,2,'#f3c9d6'); line([(249,153),(253,153),(253,158),(249,158)],'#d1a0bd',2)
    for i in range(2):
        y=147-(frame+i*5)%12; x=241+i*4+int(2*math.sin(frame*.6+i)); line([(x,y),(x+1,y-3)],'#b499bd')
    # girl at desk: back / three-quarter silhouette, hair, hoodie, headphones
    r(116,191,8,20,'#33273e'); r(103,211,35,4,'#2b2337'); ell(103,213,5,5,'#241a30'); ell(133,213,5,5,'#241a30')
    p([(105,134),(127,129),(145,138),(153,158),(145,188),(104,188),(98,167)],'#8d68b1')
    p([(105,137),(120,144),(132,140),(145,145),(148,169),(142,184),(110,184),(102,169)],'#a27ac5')
    p([(141,147),(153,149),(169,155),(165,161),(151,159),(139,155)],'#9672bc'); r(164,154+(frame%4==0),9,4,'#e8b49d')
    # long hair and face in profile
    p([(106,93),(114,83),(133,81),(145,87),(151,99),(149,113),(141,128),(141,143),(132,151),(111,146),(103,132),(101,110)],'#35243e')
    p([(111,91),(119,85),(135,85),(144,92),(148,103),(145,118),(136,126),(132,144),(115,144),(108,128),(106,107)],'#4b304d')
    p([(143,97),(151,104),(151,111),(155,115),(151,117),(150,124),(141,127),(139,119),(143,112)],'#d9a18e'); r(149,109,2,2,'#3b293c')
    p([(111,91),(121,86),(132,86),(140,89),(128,94),(119,108),(116,129),(112,136),(107,123),(107,105)],'#62405d')
    line([(112,94),(117,86),(127,83),(137,85),(143,91),(144,101)],'#c5a0ec',3); ell(133,101,14,18,'#2a2339'); ell(135,103,10,14,'#a98ad8'); ell(138,106,5,8,'#e1c7f6')
    # chair, foreground cat and tail
    p([(91,145),(109,141),(126,148),(132,185),(124,196),(98,196),(91,187)],'#382941'); p([(95,149),(110,146),(122,152),(126,185),(120,190),(101,190),(96,181)],'#4c3656'); line([(98,150),(98,177)],'#78536f',2)
    ell(253,143,22,18,'#31263e'); p([(255,150),(254,136),(261,141),(267,141),(273,135),(273,152)],'#31263e'); r(259,145,2,2,'#e7c18a'); r(268,145,2,2,'#e7c18a'); line([(273,158),(280,156),(283,150),(282,145+(frame%5==0))],'#31263e',3)
    return im.resize((600,460),Image.Resampling.NEAREST)


def render(frame, data):
    im=Image.new('RGB',(1000,568),'#151125'); d=ImageDraw.Draw(im)
    d.rounded_rectangle((7,7,992,560),radius=25,fill='#1e162e',outline='#59416c',width=2)
    d.text((27,20),'GAURAVI  /  THE COZY CODE ROOM',font=font(22,True),fill='#f3e6ff')
    d.text((972,24),'@'+USER,font=font(16),fill='#bba0e8',anchor='ra')
    im.paste(pixel_room(frame,data),(20,62)); d=ImageDraw.Draw(im)
    # data panels
    def panel(y,h,title):
        d.rounded_rectangle((634,y,976,y+h),radius=13,fill='#29203c',outline='#62477c',width=1)
        d.text((650,y+12),title,font=font(16,True),fill='#d7b9ff')
    panel(62,91,'01 / WINDOW WEATHER')
    d.text((650,96),CITY.upper(),font=font(13),fill='#a997c4')
    d.text((650,117),fit(d,data['weather'],309,font(17,True)),font=font(17,True),fill='#f5c889')
    panel(164,171,'02 / RECENT COMMITS')
    if data['commits']:
        for i,(_,repo,msg) in enumerate(data['commits']):
            y=197+i*39; d.ellipse((650,y+5,656,y+11),fill='#81d6c4'); d.text((666,y),fit(d,repo,294,font(13,True)),font=font(13,True),fill='#e4d4ff'); d.text((666,y+17),fit(d,msg,292,font(12)),font=font(12),fill='#c0b1d2')
    else: d.text((650,213),'No commits loaded yet',font=font(15),fill='#c0b1d2')
    d.text((650,316),fit(d,data['activity_note'],309,font(11)),font=font(11),fill='#a997c4')
    panel(346,176,'03 / TOP LANGUAGES')
    if data['languages']:
        for i,(name,pct) in enumerate(data['languages']):
            y=380+i*29; d.text((650,y),fit(d,name,240,font(12,True)),font=font(12,True),fill='#e8daf8'); d.text((960,y),f'{pct:.1f}%',font=font(12),fill=COLORS[i],anchor='ra'); d.rounded_rectangle((650,y+16,960,y+21),radius=2,fill='#493957'); d.rounded_rectangle((650,y+16,650+max(3,round(310*pct/100)),y+21),radius=2,fill=COLORS[i])
    else: d.text((650,396),'No language data loaded yet',font=font(14),fill='#c0b1d2')
    d.text((650,503),fit(d,data['language_note'],310,font(11)),font=font(11),fill='#a997c4')
    d.text((22,537),'BUILD. LEARN. REPEAT.',font=font(14,True),fill='#d2b6fa')
    d.text((976,538),data['updated']+'  /  Open-Meteo',font=font(12),fill='#bba8d4',anchor='ra')
    return im


def main():
    preview = '--preview' in sys.argv
    if preview:
        data=dict(weather='Awaiting first refresh',kind='unknown',day=False,commits=[],languages=[],activity_note='Run the GitHub workflow to load',language_note='Run the GitHub workflow to load',updated='Initial preview')
    else: data=collect()
    frames=[render(i,data) for i in range(20)]
    OUT.parent.mkdir(parents=True,exist_ok=True)
    # Real GIF: does not depend on SVG animation or JavaScript support in GitHub.
    frames[0].save(OUT,save_all=True,append_images=frames[1:],duration=150,loop=0,optimize=True,disposal=1)
    if preview: frames[0].save(ROOT.parent/'cozy-room-preview.png')
    print(f'Wrote {OUT}')

if __name__=='__main__': main()
