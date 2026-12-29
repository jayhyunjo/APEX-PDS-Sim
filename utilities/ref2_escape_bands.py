"""350 nm photons: emission-angle band x fate, with pTP-LAr face encounters and Rayleigh scatters."""
import sys, glob, numpy as np, uproot, awkward as ak
HC=1239.841984e-6
BANDS=["toward LAr, <48.7 (escape cone)","toward LAr, 48.7-62.2","toward LAr, >62.2 (film-trapped)",
       "toward plate, >62.2 (film-trapped)","toward plate, 48.7-62.2 (silica-guided)","toward plate, <48.7 (reaches plate)"]
C1,C2=np.cos(np.radians(48.7)),np.cos(np.radians(62.2))
def band(c):
    a=abs(c); k=0 if a>C1 else (1 if a>C2 else 2)
    return k if c<0 else 5-k
FATES=["out pTP face","silica edges","plate back","gap/other","absorbed in plate","on SiPM","foil"]
def run(tag,nmax=None):
    T=np.zeros((6,len(FATES))); ENC=np.zeros((6,len(FATES))); RAY=np.zeros((6,len(FATES))); ngen=0
    files=sorted(glob.glob(tag+"_*.root"))[:nmax]
    for fn in files:
        f=uproot.open(fn); m=f["meta"].arrays(library="ak")[0]
        V=dict(zip(np.asarray(m["volumeCodeMap.second"]).tolist(), list(m["volumeCodeMap.first"])))
        P=dict(zip(np.asarray(m["processCodeMap.second"]).tolist(), list(m["processCodeMap.first"])))
        ray=[k for k,v in P.items() if v=="OpRayleigh"]; ray=ray[0] if ray else -99
        a=f["output"].arrays(["trackKE","trackVolume","trackProcess","trackPosX","trackPosY","trackPosZ","trackMomX","trackMomY","trackMomZ","mcparticlecount"],library="ak")
        ngen+=int(ak.sum(a["mcparticlecount"]))
        for ev in range(len(a)):
            e=a[ev]
            for i in range(len(e["trackKE"])):
                k0=e["trackKE"][i][0]
                if k0<=0: continue
                wl=HC/k0
                if not (200<=wl<390): continue
                mx,my,mz=e["trackMomX"][i][0],e["trackMomY"][i][0],e["trackMomZ"][i][0]
                b=band(mx/np.sqrt(mx*mx+my*my+mz*mz))
                x=np.asarray(e["trackPosX"][i]); y=np.asarray(e["trackPosY"][i]); z=np.asarray(e["trackPosZ"][i])
                lv=V[int(e["trackVolume"][i][-1])]
                if lv.startswith("sipm"): k=5
                elif lv.startswith("vik") or lv.startswith("foil"): k=6
                elif lv.startswith("world") or lv=="inner_surface":
                    ins=(x>=-3.0006)&(x<=5.5001)&(abs(y)<=225.001)&(abs(z)<=247.501)
                    j=np.flatnonzero(ins)
                    if not len(j): k=3
                    else:
                        j=j[-1]; xe,ye,ze=x[j],y[j],z[j]
                        if abs(xe+3.0005)<2e-4 and abs(ye)<225 and abs(ze)<247.5: k=0
                        elif abs(xe-5.5)<1e-4: k=2
                        elif -3.0<=xe<=-1.0 and (abs(abs(ye)-225)<1e-3 or abs(abs(ze)-247.5)<1e-3): k=1
                        else: k=3
                else: k=4
                T[b,k]+=1
                ENC[b,k]+=int((np.abs(x+3.0005)<5e-5).sum())
                RAY[b,k]+=int((np.asarray(e["trackProcess"][i])==ray).sum())
    print(f"\n== {tag}: {ngen} photons; 350 nm emitted {100*T.sum()/ngen:.2f} % of generated")
    print("isotropic expectation per band (%% of emitted): cone %.1f, 48.7-62.2 %.1f, >62.2 %.1f (each hemisphere)"%(50*(1-C1),50*(C1-C2),50*C2))
    print("%-42s %6s | "%("band (% of generated)","total")+" ".join("%9s"%f[:9] for f in FATES))
    for b in range(6):
        print("%-42s %6.2f | "%(BANDS[b],100*T[b].sum()/ngen)+" ".join("%9.2f"%(100*v/ngen) for v in T[b]))
    print("%-42s %6.2f | "%("all",100*T.sum()/ngen)+" ".join("%9.2f"%(100*v/ngen) for v in T.sum(0)))
    with np.errstate(all="ignore"):
        print("mean pTP-LAr face encounters per photon, by band:", " ".join("%.1f"%v for v in ENC.sum(1)/T.sum(1)))
        print("mean Rayleigh scatters per photon, by band:      ", " ".join("%.2f"%v for v in RAY.sum(1)/T.sum(1)))
for t in sys.argv[1:]: run(t)
