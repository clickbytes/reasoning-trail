import csv,sys
rows=list(csv.DictReader(open(sys.argv[1])))
def f(x):
    try: return float(x)
    except: return None
out=[]
for r in rows:
    ins=f(r['pl_insol']); rad=f(r['pl_rade']); m=f(r['pl_bmasse']); d=f(r['sy_dist'])
    rocky = (rad is not None and rad<=1.8) or (rad is None and m is not None and m<=6)
    hz = ins is not None and 0.25<=ins<=1.6
    if rocky and hz: out.append((d,r['pl_name'],rad,m,ins,f(r['pl_eqt']),r['st_spectype'],f(r['st_teff']),r['discoverymethod']))
out.sort()
print("total planets <153pc:",len(rows))
print("with insolation:",sum(1 for r in rows if f(r['pl_insol'])),"; rocky-size known:",sum(1 for r in rows if f(r['pl_rade']) or f(r['pl_bmasse'])))
print("rocky (<=1.8Re or <=6Me) in 0.25-1.6 S_earth:",len(out))
print("%-22s %6s %5s %6s %6s %6s %8s"%("name","d_ly","Re","Me","S","Teq","Teff"))
for d,n,rad,m,ins,t,sp,te,meth in out:
    print("%-22s %6.0f %5s %6s %6.2f %6s %8s"%(n,d*3.2616,rad,None if m is None else round(m,1),ins,t,te))
