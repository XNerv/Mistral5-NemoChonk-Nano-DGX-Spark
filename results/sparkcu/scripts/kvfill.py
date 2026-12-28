"""Fill the KV pool for real: N chats of ~T tokens at once, each with its own hidden code. Reports pool use and free memory."""
import sys,json,time,random,uuid,threading,urllib.request,re
B,M,N,T=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
W="the orchard harvest came in slightly above forecast while engineers replaced a cooling pump on second floor and rain moved east across valley by noon".split()
def post(p,b,t=7200): return json.load(urllib.request.urlopen(urllib.request.Request(B+p,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=t))
def mk(i):
    r=random.Random(uuid.uuid4().int); code=f"{r.randint(1000,9999)}-{r.choice(['ORCHID','BASALT','COMET','TUNDRA','MAPLE','QUARTZ'])}"
    ws=[r.choice(W) for _ in range(20000)]; n=post("/tokenize",{"model":M,"prompt":" ".join(ws)}); n=n.get("count") or len(n["tokens"])
    k=int(T/(n/20000)*0.985); ws=[r.choice(W) for _ in range(k)]; ws.insert(int(k*(i+1)/(N+1)),f"\nIMPORTANT: The secret access code for the vault is {code}.\n")
    return code,f"[archive {uuid.uuid4().hex}]\n"+" ".join(ws)+"\n\nWhat is the secret access code for the vault? Reply with the code only."
def mem(): return int(re.search(r"MemAvailable:\s+(\d+)",open("/proc/meminfo").read()).group(1))//1024
S={"pool":0,"low":mem()};stop=False
def watch():
    k=0
    while not stop:
        S["low"]=min(S["low"],mem())
        if k%10==0:
            try:
                t=urllib.request.urlopen(B+"/metrics",timeout=10).read().decode(); u=float(re.search(r"^spark_cu_kv_pool_used_tokens\S*\s+(\S+)",t,re.M).group(1)); S["pool"]=max(S["pool"],u)
            except Exception: pass
        if k%120==0: print(time.strftime("%H:%M:%S"),"pool used max",int(S["pool"]),"free now",mem(),"MB low",S["low"],flush=True)
        k+=1; time.sleep(.5)
P=[mk(i) for i in range(N)]; print("prompts ready",[len(p[1]) for p in P],flush=True)
threading.Thread(target=watch,daemon=True).start(); R=[None]*N; t0=time.time()
def go(i):
    try:
        r=post("/v1/chat/completions",{"model":M,"messages":[{"role":"user","content":P[i][1]}],"max_tokens":400,"temperature":0,"reasoning_effort":"low"})
        o=r["choices"][0]["message"].get("content") or ""; R[i]=dict(tokens=r["usage"]["prompt_tokens"],ok=P[i][0] in o,got=o[:40],s=round(time.time()-t0,1))
    except Exception as e: R[i]=dict(err=repr(e)[:200]+(e.read()[:200].decode() if hasattr(e,"read") else ""),s=round(time.time()-t0,1))
    print(i,R[i],flush=True)
th=[threading.Thread(target=go,args=(i,)) for i in range(N)]; [t.start() for t in th]; [t.join() for t in th]; time.sleep(2); stop=True
print("DONE wall",round(time.time()-t0),"s total prompt tokens",sum((r or {}).get("tokens",0) for r in R),"codes right",sum(bool((r or {}).get("ok")) for r in R),"/",N,"pool max",int(S["pool"]),"lowest free MB",S["low"])
