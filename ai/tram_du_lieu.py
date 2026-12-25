# -*- coding: utf-8 -*-
"""
DỮ LIỆU CHO TRANG "TRẠM XANH ĐỎ"  ->  .../tinhieu/ai/tram/

Đọc data/ngay + kết quả của Hội đồng AI và 3 thời tiết, ghi 3 file vào ai_web/tram/:
  nen.json        nến ngày 320 phiên gần nhất
  tuan.json       nến tuần các năm trước (để biểu đồ tuần kín màu)
  chienluoc.json  tín hiệu + kết quả kiểm nghiệm 17 chiến lược, lệnh bot đang theo
File này CHỈ ĐỌC dữ liệu, không đổi luật mua bán của bot.

Chạy: python ai/tram_du_lieu.py   (chạy sau hoi_dong_loc.py và ba_thoi_tiet.py)
"""
import csv, datetime as dt, json, os, re, sys

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(GOC, "ai"))
import numpy as np
import backtest_hoi_dong as B

NEN = os.path.join(GOC, "data", "ngay")
WEB = os.path.join(GOC, "ai_web")
RA = os.path.join(WEB, "tram")
os.makedirs(RA, exist_ok=True)


def ghi(ten, x):
    t = json.dumps(x, ensure_ascii=False, separators=(",", ":"), default=lambda v: v.item())
    if "NaN" in t:
        raise ValueError(ten + " có số lỗi (NaN)")
    open(os.path.join(RA, ten), "w", encoding="utf-8").write(t)
    print("Đã ghi", ten, len(t) // 1024, "KB")


# ---------- 1. NẾN NGÀY ----------
_ng = re.search(r'NGANH = """(.*?)"""', open(os.path.join(GOC, "bot.py"), encoding="utf-8").read(), re.S).group(1)
NG = {m: l.split(":")[0].strip() for l in _ng.strip().splitlines() for m in l.split(":")[1].split()}
D = {}
for f in sorted(os.listdir(NEN)):
    if f.endswith(".csv"):
        r = list(csv.reader(open(os.path.join(NEN, f), encoding="utf-8")))[1:]
        D[f[:-4]] = [(x[0], *map(float, x[1:])) for x in r if len(x) > 5 and float(x[4]) > 0]
cal=sorted({x[0] for x in D['VNINDEX']})[-320:];ix={d:i for i,d in enumerate(cal)}
out={'lich':cal,'ma':{}}
for m,r in D.items():
    r=[x for x in r if x[0] in ix]
    if len(r)<30:print('ngan',m,len(r));continue
    I=[ix[x[0]] for x in r]
    e={'i':I[0] if I==list(range(I[0],I[0]+len(I))) else I}
    for k,j in zip('ohlc',(1,2,3,4)):e[k]=[round(x[j],2) for x in r]
    e['v']=[round(x[5]/100) for x in r]
    if r[-1][0]!=cal[-1]:print('cu',m,r[-1][0])
    e['n']=NG.get(m,'Khác');out['ma'][m]=e
nen = out

# ---------- 2. CHIẾN LƯỢC ----------
C = B.nap(); TT = B.thoi_tiet(C); H = B.chuan_bi_hoi_dong(C)
lich = cal
hd = json.load(open(os.path.join(WEB, "hoi_dong.json"), encoding="utf-8"))
ba = json.load(open(os.path.join(WEB, "ba_thoi_tiet.json"), encoding="utf-8"))
def st(h,l,c,n,k):
    A=B.atr(h,l,c,n);N=len(c);u=np.full(N,np.nan);d=u.copy();t=np.ones(N,int);ok=False
    for i in range(N):
        if np.isnan(A[i]):continue
        m=(h[i]+l[i])/2;a,b=m+k*A[i],m-k*A[i]
        if ok:
            if c[i-1]<=u[i-1]:a=min(a,u[i-1])
            if c[i-1]>=d[i-1]:b=max(b,d[i-1])
            t[i]=-1 if t[i-1]>0 and c[i]<d[i-1] else 1 if t[i-1]<0 and c[i]>u[i-1] else t[i-1]
        u[i],d[i]=a,b;ok=True
    return t
def cat(a,b):
    return np.where(np.isnan(b),0,np.where(a>b,1,-1))
def leo(c,n,f,s):
    m=B.sma(c,n);a,b=B.ema(c,f),B.ema(c,s);t=np.zeros(len(c),int)
    for i in range(1,len(c)):
        t[i]=t[i-1]
        if np.isnan(m[i]) or np.isnan(b[i]):continue
        if c[i]>m[i]:t[i]=1
        elif a[i]<b[i]:t[i]=-1
    return t
XH={'n10':lambda s:leo(s['c'],10,3,5),'n20':lambda s:leo(s['c'],20,5,10),'n50':lambda s:leo(s['c'],50,10,20),
 'st2':lambda s:st(s['h'],s['l'],s['c'],10,2),'st3':lambda s:st(s['h'],s['l'],s['c'],10,3),
 'e921':lambda s:cat(B.ema(s['c'],9),B.ema(s['c'],21)),'e2050':lambda s:cat(B.ema(s['c'],20),B.ema(s['c'],50))}
def tk(L):
    x=B.thong_ke(L);return dict(n=x['lenh'],w=round(x['thang']*100,1),r=round(x['lai']*100,2)) if x['lenh'] else dict(n=0,w=0,r=0)
def goi(L):
    a=tk(L);x=B.thong_ke(L);a.update(g=round(x['giu'],1),nl=x['nam_lo'],nn=x['so_nam'],h=tk([y for y in L if y['d']<='2022-12-31'])['r'],t=tk([y for y in L if y['d']>'2022-12-31'])['r'],tt=[tk([y for y in L if y['tt']==z])['r'] for z in('TOT','TT','XAU')],n26=tk([y for y in L if y['d']>='2026'])['r']);return a
kq={};M={m:{} for m in C['S']}
for k,f in XH.items():
    L=[]
    for m,s in C['S'].items():
        t=f(s);N=len(t);fl=[i for i in range(1,N) if t[i]!=t[i-1] and t[i]!=0];c=s['c']
        for q,i in enumerate(fl):
            d=s['ngay'][i]
            if d in ix:M[m].setdefault(k,[]).append([ix[d],int(t[i])])
            if t[i]>0 and s['gt'][i]>=1 and q+1<len(fl):
                j=min(max(fl[q+1],i+2),N-1);L.append(dict(m=m,d=d,r=c[j]/c[i]-1-.004,g=j-i,tt=TT.get(d,'TT')))
    kq[k]=goi(L);pass
for tp in B.TRUONG_PHAI:
    L=B.chay_truong_phai(C,tp,TT);kq[tp]=goi(L);pass
    for m,s in C['S'].items():
        r=[[ix[s['ngay'][i]],1] for i in np.flatnonzero(s['tin'][tp]['buy']) if s['ngay'][i] in ix]
        if r:M[m][tp]=r
# phá đỉnh 3 phiên: T1 7% bán 1/2, T2 12%, SL đáy 3 phiên tối đa 7%, 20 phiên
L=[]
for m,s in C['S'].items():
    o,h,l,c=s['o'],s['h'],s['l'],s['c'];N=len(c);p=B.roll_max_prev(h,3);het=-1
    for i in range(4,N):
        if not c[i]>p[i]:continue
        d=s['ngay'][i]
        if i<=het or not s['gt'][i]>=1:continue
        v=c[i];sl=max(min(l[i-2:i+1]),v*.93);t1,t2=v*1.07,v*1.07*1.0463;da=[];tp1=False;dong=None
        for j in range(i+2,N):
            if not tp1 and h[j]>=t1:tp1=True;da.append((.5,max(t1,o[j])));sl=max(sl,v)
            con=1-sum(x for x,_ in da)
            if tp1 and h[j]>=t2:da.append((con,max(t2,o[j])));dong=j;break
            if c[j]<sl or(not tp1 and j-i>=20):da.append((con,c[j]));dong=j;break
        het=dong if dong else N
        if d in ix:M[m].setdefault('pd3',[]).append([ix[d],1])
        if dong:L.append(dict(m=m,d=d,r=sum(x*y for x,y in da)/v-1-.004,g=dong-i,tt=TT.get(d,'TT')))
kq['pd3']=goi(L);pass
T_=B.TRUONG_PHAI;w=np.array([hd['trong_so'][x] for x in T_])
for m in M:
    d=H[m]['M'][:,-1];M[m]['d']=[int(x) for x in d];M[m]['S']=round(float(w@d/w.sum()),2)
b=lambda x,ks:{k:x.get(k) for k in ks}
O='ma hang gia ngay_tin_hieu vao sl sl_hien t1 t2 nguon lai phien trang_thai ly_do'.split()
out=dict(ngay=hd['ngay'],tt=hd['thoi_tiet'],e20=hd['vni_e20'],e50=hd['vni_e50'],phai=T_,w=w.tolist(),kq=kq,ma=M,
 mua=[b(x,O) for x in hd['mua']],cho=[b(x,['ma','hang','nguon','kich_hoat','tu_ngay','ly_do','gia']) for x in hd['cho']],
 so=dict(tu=hd['so']['tu_ngay'],giu=hd['so']['tk_giu'],dong=hd['so']['tk_dong']),
 tk=[dict(ten='Hội đồng (Bắt Đáy + VSA)',nav=[round(x[1]/1e9*100,2) for x in hd['tk']['nav']],ngay=[x[0] for x in hd['tk']['nav']],n=hd['tk']['so_lenh'],w=hd['tk']['thang'],sut=hd['tk']['dinh_sut'],vni=hd['tk']['vni'],nam=[[x['nam'],x['lai'],x['vni']] for x in hd['tk']['theo_nam']]),
  dict(ten='Đổi luật theo thời tiết',nav=[round(x[1]/1e9*100,2) for x in ba['tk']['nav']],n=ba['tk']['so_lenh'],w=ba['tk']['thang'],sut=ba['tk']['dinh_sut'],nam=[[x['nam'],x['lai'],x['vni']] for x in ba['tk']['theo_nam']])],
 ba=dict(dung=ba['dung'],luat=ba['luat'],mua=[b(x,['ma','ngay_mua','vao','gia','lai','phien','thoat','pp']) for x in ba['mua']],ban=[b(x,['ma','ngay_mua','vao','gia','lai','phien','pp']) for x in ba['ban']]))

nen["bt"] = {a: dict(thang=kq[k]["w"], tb=kq[k]["r"], tb2=kq[k]["t"]) for a, k in (("t", "n10"), ("x", "n20"), ("d", "n50"))}
ghi("nen.json", nen); ghi("chienluoc.json", out)

# ---------- 3. NẾN TUẦN CŨ ----------
R = NEN + os.sep; L = set(cal); ma = nen["ma"]; out = {}
wk=lambda d:(dt.date.fromisoformat(d).toordinal()-1)//7
for m in ma:
    r=[(x[0],*map(float,x[1:])) for x in list(csv.reader(open(R+m+'.csv',encoding='utf-8')))[1:]]
    k0=wk(next(x[0] for x in r if x[0] in L));W={}
    for x in r:
        k=wk(x[0])
        if k>k0:break
        if k not in W:W[k]=list(x)
        else:
            w=W[k];w[0]=x[0];w[2]=max(w[2],x[2]);w[3]=min(w[3],x[3]);w[4]=x[4];w[5]+=x[5]
    w=[W[k] for k in sorted(W)][-190:]
    out[m]=dict(t=[x[0] for x in w],o=[round(x[1],2) for x in w],h=[round(x[2],2) for x in w],l=[round(x[3],2) for x in w],c=[round(x[4],2) for x in w],v=[round(x[5]/100) for x in w])
ghi("tuan.json", out)
