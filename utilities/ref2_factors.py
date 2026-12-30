"""Usage: ref2_factors.py "runs_*.root" ["more_*.root" ...]
(a) 350 nm absorbed in the plate, (b) 350 nm on a SiPM, (c) 430 nm detected per plate-absorbed photon; plus backward (front-side) 350 escape."""
import sys, glob, numpy as np, uproot, awkward as ak
def run(pat):
    n={}; ngen=0; npe=0
    for fn in sorted(glob.glob(pat)):
        f=uproot.open(fn); m=f["meta"].arrays(library="ak")[0]
        P=dict(zip(np.asarray(m["processCodeMap.second"]).tolist(), list(m["processCodeMap.first"])))
        V=dict(zip(np.asarray(m["volumeCodeMap.second"]).tolist(), list(m["volumeCodeMap.first"])))
        a=f["output"].arrays(["ptkWavelength0","ptkLastProcess","ptkLastVolume","ptkLastX","mcpecount","mcparticlecount"],library="ak")
        ngen+=int(ak.sum(a["mcparticlecount"])); npe+=int(ak.sum(a["mcpecount"]))
        w,p,v,x=[np.asarray(ak.flatten(a[b])) for b in ("ptkWavelength0","ptkLastProcess","ptkLastVolume","ptkLastX")]
        vn=np.array([V[int(i)] for i in v]); absd=np.array([P[int(i)] for i in p])=="Attenuation"
        sip=np.char.startswith(vn,"sipm"); lar=np.char.startswith(vn,"world")|(vn=="inner_surface")
        uv=(w>=200)&(w<390); bl=w>=390
        for k,s in (("a",uv&absd&(vn=="WLS")),("b",uv&sip),("s430",bl&sip),("back",uv&lar&(x<0)&(np.abs(x-6.5)>1e-3))):
            n[k]=n.get(k,0)+int(s.sum())
    g=ngen/100
    return dict(pce=npe/g, a=n["a"]/g, b=n["b"]/g, s430=n["s430"]/g, back=n["back"]/g, c=100*n["s430"]/n["a"], ngen=ngen)
if __name__=="__main__":
    print("%-22s %6s %7s %7s %8s %9s %s"%("run","PCE","(a)","(b)","back350","430 SiPM","(c)=430 on SiPM per plate-absorbed, %"))
    for pat in sys.argv[1:]:
        r=run(pat); print("%-22s %6.2f %7.2f %7.2f %8.2f %9.2f %6.1f"%(pat.split("/")[-1].replace("_*.root",""),r["pce"],r["a"],r["b"],r["back"],r["s430"],r["c"]))
