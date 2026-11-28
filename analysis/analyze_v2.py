# v2 분석 — 독립심사 반영: ①좌표 정밀화(주소일치>건물번호 지오코딩>근사) ②「등록상 24시간」과 「밤에 실제로 쓰기 쉬운 24시간(엄격)」 분리
# ③거리 기준 150m(목표)·300m(최소선) ④단계: 1)경로당·행정복지센터 안 낮 전용 AED를 바깥 24시간 함으로 이전 2)빈 곳만 신규 ⑤아파트 단지 경로당은 신규 구입 제외
import csv,json,math,re,os,collections,datetime
B=os.path.dirname(os.path.abspath(__file__))+'/..'
def hav(a,b,c,d):
    R=6371000;p=math.radians;x=math.sin(p(c-a)/2)**2+math.cos(p(a))*math.cos(p(c))*math.sin(p(d-b)/2)**2;return 2*R*math.asin(math.sqrt(x))
def akey(t):
    t=re.sub(r'\(.*?\)','',t or '').replace('울산광역시','').replace('중구','')
    m=re.search(r'([가-힣0-9]+(?:로|길))\s*(\d+(?:-\d+)?)',t); return (m.group(1),m.group(2)) if m else None
DAYS=['MONDAY','TUESDAY','WEDNESDAY','THURSDAY','FRIDAY','SATURDAY','SUNDAY','HOLIDAY']
A=json.load(open(f'{B}/raw/egen_aed_junggu_raw_20261128.json',encoding='utf-8'))['items']
GOOD=['경비실','보안실','매장 내','공영주차장','시장철물','번영로 주차장','족발거리','공중화장실','외부 승강기','본관1층 로비','1층 안내데스크','벽면','102동 앞','1층 북서측 입구']
BAD=['층 ','유치장','병동','미탑승','현장','관리사무','관리실','관리소','학교','테크노','피트니스','로비입구','수영장','행정복지센터','노인복지관','체험관','CGV','실내','보건소','도서관','커뮤니티']
def cls(x):
    v=[(x.get(k) or '') for k in DAYS]
    reg=all('00:00~24:00' in s for s in v)
    if not reg: return 'limited'
    txt=(x.get('TITLE') or '')+' '+(x.get('SUB_TITLE') or '')
    good=any(g in txt for g in GOOD) and not any(b in (x.get('SUB_TITLE') or '') for b in ['26층','유치장','병동','미탑승'])
    if 'GS25' in txt or 'CU' in txt: good=True
    if any(b in txt for b in ['건설','공동주택']) : good=False
    return 'night' if good else 'reg24'
aed=[]
for x in A:
    s=(x.get('ADDRROAD') or '')+' '+(x.get('ADDRLAGE') or '')
    aed.append(dict(sno=x['SNO'],name=x.get('TITLE',''),place=x.get('SUB_TITLE',''),addr=x.get('ADDRROAD') or x.get('ADDRLAGE') or '',lat=float(x['LAT']),lon=float(x['LON']),c=cls(x),chk=x.get('CHKDAY',''),
        jg=('울산광역시 중구' in s and '북구' not in (x.get('ADDRROAD') or '')),mon=x.get('MONDAY') or '',sun=x.get('SUNDAY') or ''))
jg=[a for a in aed if a['jg']]
cnt=collections.Counter(a['c'] for a in jg)
# 경로당 좌표
rows=list(csv.DictReader(open(f'{B}/raw/울산중구_경로당_20250630.csv',encoding='cp949')))
G1=json.load(open(f'{B}/work_geocode_cache.json',encoding='utf-8')); GH=json.load(open(f'{B}/work_geocode_hn.json',encoding='utf-8'))
APT=re.compile(r'아파트|APT|단지|LH|엘에이치|푸르지오|래미안|e편한|아이파크|에일린|캐슬|선경|동원|삼일|큰마을|빌리지|맨션|타운|유보라|센트리지|e-편한|이편한|롯데')
kyr=[]; hnval=[]
for r in rows:
    k=r['시설명']+'|'+r['주  소']; ak=akey(r['주  소'])
    same=[a for a in aed if ak and akey(a['addr'])==ak]; same.sort(key=lambda a:{'night':0,'reg24':1,'limited':2}[a['c']])
    if same:
        lat,lon,src=same[0]['lat'],same[0]['lon'],'정밀(AED 주소 일치)'
        if GH.get(k): hnval.append(hav(GH[k][0],GH[k][1],lat,lon))
    elif GH.get(k): lat,lon,src=GH[k][0],GH[k][1],'정밀(건물번호 일치)'
    else: lat,lon,src=G1[k][0],G1[k][1],'근사(도로 단위)'
    inside=[a for a in same if a['c']=='limited' and re.search(r'경로|어르신|노인',a['name'])]
    kyr.append(dict(name=r['시설명'],addr=r['주  소'],members=int(r['입소인원수']) if r['입소인원수'].isdigit() else 20,lat=lat,lon=lon,src=src,apt=bool(APT.search(r['시설명'])),
        inside_aed=(inside[0]['sno'] if inside else None),same_aed=[a['sno'] for a in same]))
def nearest(k,pool): return min(hav(k['lat'],k['lon'],a[0],a[1]) for a in pool) if pool else 1e9
night=[(a['lat'],a['lon']) for a in aed if a['c']=='night']; reg=[(a['lat'],a['lon']) for a in aed if a['c'] in ('night','reg24')]
for k in kyr: k['d_night']=round(nearest(k,night)); k['d_reg']=round(nearest(k,reg))
def cov(pool,R): return sum(1 for k in kyr if nearest(k,pool)<=R)
def covw(pool,R): return sum(k['members'] for k in kyr if nearest(k,pool)<=R)
W=sum(k['members'] for k in kyr)
# 1단계: 낮 전용 AED 바깥 이전(경로당 안 + 행정복지센터)
relo=[a for a in jg if a['c']=='limited' and (re.search(r'경로|어르신',a['name']) or '행정복지센터' in a['name'])]
pool1=night+[(a['lat'],a['lon']) for a in relo]
# 2단계: 남은 빈 경로당 중 아파트 단지 외 경로당 자리에 신규 — 탐욕적 최대 피복(등록 회원 가중, R)
def greedy(pool,R,n,cands):
    pool=list(pool); picks=[]; curve=[]
    for _ in range(n):
        unc=[k for k in kyr if nearest(k,pool)>R]
        best=None
        for c in cands:
            if (c['lat'],c['lon']) in pool: continue
            g=[k for k in unc if hav(c['lat'],c['lon'],k['lat'],k['lon'])<=R]; w=sum(k['members'] for k in g)
            if w and (best is None or w>best[1]): best=(c,w,g)
        if not best: break
        pool.append((best[0]['lat'],best[0]['lon'])); picks.append(dict(name=best[0]['name'],addr=best[0]['addr'],src=best[0]['src'],d_before=nearest(best[0],pool[:-1]),newly=[k['name'] for k in best[2]],gain=best[1]))
        curve.append((len(picks),cov(pool,R),covw(pool,R)))
    return pool,picks,curve
cands=[k for k in kyr if not k['apt'] and not k['inside_aed']]
res={}
for R in (300,150):
    p2,picks,curve=greedy(pool1,R,15,cands)
    res[R]=dict(now_night=cov(night,R),now_night_w=covw(night,R),now_reg=cov(reg,R),after_relo=cov(pool1,R),after_relo_w=covw(pool1,R),curve=curve,picks=picks)
# 심정지 기대 건수: 울산 발생률 64.7/10만(2023, 질병청 PHWR) × 중구 인구
pop=202377; arrests=round(pop*64.7/100000)
out=dict(cnt=dict(cnt),relo=[(a['name'],a['place'],a['mon']) for a in relo],n_relo=len(relo),kyr_n=len(kyr),W=W,
  src_cnt=dict(collections.Counter(k['src'] for k in kyr)),hn_val=[round(x) for x in hnval],apt_n=sum(k['apt'] for k in kyr),
  res=res,arrests_year=arrests,arrests_home=round(arrests*0.448))
json.dump(dict(out=out,kyr=kyr,aed=aed),open(f'{B}/out_v2.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps({k:v for k,v in out.items() if k!='res'},ensure_ascii=False))
for R in (300,150):
    r=res[R]; print(R,'now_night',r['now_night'],'now_reg',r['now_reg'],'after_relo',r['after_relo'],'w',r['now_night_w'],r['after_relo_w'],'/',W)
    for c in r['curve']: print('  ',c)
    for p in r['picks'][:15]: print('   ',p['name'],p['src'][:2],round(p['d_before']),p['gain'],len(p['newly']))
