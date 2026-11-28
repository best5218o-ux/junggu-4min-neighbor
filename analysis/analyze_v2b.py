# 정밀 좌표 경로당(38곳)만으로 1단계(낮 전용 AED 바깥 이전)·2단계(빈 곳 신규) 효과 재계산 + 89곳 전체 참고치
import json,math,re,os
B=os.path.dirname(os.path.abspath(__file__))+'/..'
V=json.load(open(f'{B}/out_v2.json',encoding='utf-8')); aed=V['aed']; K=V['kyr']
def hav(a,b,c,d):
    R=6371000;p=math.radians;x=math.sin(p(c-a)/2)**2+math.cos(p(a))*math.cos(p(c))*math.sin(p(d-b)/2)**2;return 2*R*math.asin(math.sqrt(x))
night=[(a['lat'],a['lon']) for a in aed if a['c']=='night']
relo=[(a['lat'],a['lon']) for a in aed if a['jg'] and a['c']=='limited' and (re.search(r'경로|어르신',a['name']) or '행정복지센터' in a['name'])]
def near(k,pool): return min(hav(k['lat'],k['lon'],x,y) for x,y in pool)
def run(S,R,N):
    p0=sum(1 for k in S if near(k,night)<=R); pool=night+relo; p1=sum(1 for k in S if near(k,pool)<=R)
    cands=[k for k in S if not k['apt'] and not k['inside_aed']]; picks=[]
    for _ in range(N):
        unc=[k for k in S if near(k,pool)>R]; best=None
        for c in cands:
            g=[k for k in unc if hav(c['lat'],c['lon'],k['lat'],k['lon'])<=R]; w=sum(k['members'] for k in g)
            if w and (best is None or w>best[1]): best=(c,w,g)
        if not best: break
        pool=pool+[(best[0]['lat'],best[0]['lon'])]; picks.append((best[0]['name'],best[0]['src'][:2],round(near(best[0],pool[:-1])),len(best[2])))
    p2=sum(1 for k in S if near(k,pool)<=R)
    W=sum(k['members'] for k in S); w0=sum(k['members'] for k in S if near(k,night)<=R)
    return dict(n=len(S),now=p0,after_relo=p1,after_new=p2,new_used=len(picks),picks=picks,W=W,w0=w0,
                w1=sum(k['members'] for k in S if near(k,night+relo)<=R),w2=sum(k['members'] for k in S if near(k,pool)<=R))
P=[k for k in K if k['src'].startswith('정밀')]
out={'precise300':run(P,300,15),'precise150':run(P,150,15),'all300':run(K,300,15),'all150':run(K,150,15)}
json.dump(out,open(f'{B}/out_v2b.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
for k,v in out.items(): print(k,{x:y for x,y in v.items() if x!='picks'}); print('   ',v['picks'])
