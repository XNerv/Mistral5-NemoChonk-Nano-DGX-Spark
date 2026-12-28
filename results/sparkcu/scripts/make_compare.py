#!/usr/bin/env python3
"""make_compare.py RAW_OLD RAW_NEW OUTDIR [KV_OLD KV_NEW]  -> charts/engines_overview.png, charts/engines_prompt_types.png, compare.json"""
import json,sys,os,glob,re
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, numpy as np
from matplotlib import font_manager
O,N,OUT=sys.argv[1:4]; KO,KN=(float(x) for x in (sys.argv[4:6] or (0,0)))
def load(d): return {int(re.search(r"_c(\d+)\.",f).group(1)):json.load(open(f)) for f in glob.glob(d+"/sweep_t0_c*.json")}
def pre(d):
    r={}
    for f in ("prefill_small.json","prefill_cold.json"):
        if os.path.exists(f"{d}/{f}"):
            for x in json.load(open(f"{d}/{f}")):
                if not x["error"]: r.setdefault(x["target"],[]).append(x["prefill_tok_s"])
    return {k:max(v) for k,v in r.items()}          # best of the runs at that size
o,n=load(O),load(N); po,pn=pre(O),pre(N)
fam=next((x for x in ("Helvetica Neue","Helvetica","Arial") if any(x==f.name for f in font_manager.fontManager.ttflist)),"DejaVu Sans")
BG,T1,T2,GR,NEW,OLD="#191919","#efefef","#a8a8a8","#333333","#338ced","#8a8a8a"
plt.rcParams.update({"font.family":fam,"font.size":14,"figure.facecolor":BG,"axes.facecolor":BG,"text.color":T1,"xtick.color":T2,"ytick.color":T2,"axes.edgecolor":"#444","axes.labelcolor":T2})
def clean(ax):
    for s in("top","right","left"): ax.spines[s].set_visible(False)
    ax.grid(axis="y",color=GR,lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0)
def lines(ax,key,title,sub,fmt,lower=False):
    top=0
    for d,c,z in((o,OLD,2),(n,NEW,3)):
        xs=sorted(d); ys=[d[x][key] for x in xs]; top=max(top,*ys)
        ax.plot(xs,ys,color=c,lw=2.8,marker="o",ms=8,mec=BG,mew=1.8,zorder=z)
        for x,y in zip(xs,ys):
            if x in(1,2,4,8):
                above=(y>=max(o[x][key],n[x][key])); ax.annotate(fmt(y),(x,y),textcoords="offset points",xytext=(0,11 if above else -22),ha="center",fontsize=14,color=T1 if c==NEW else T2,fontweight="bold" if c==NEW else "normal")
    ax.set_ylim(0,top*1.2); ax.set_xlim(.6,8.4); ax.set_xticks(range(1,9)); ax.set_xlabel("users at once"); head(ax,title,sub); clean(ax)
def head(ax,t,s): ax.text(0,1.16,t,transform=ax.transAxes,fontsize=18,fontweight="bold",color=T1); ax.text(0,1.065,s,transform=ax.transAxes,fontsize=13,color=T2)
fig=plt.figure(figsize=(16,12.4),dpi=120); gs=fig.add_gridspec(3,2,left=.055,right=.975,top=.81,bottom=.075,hspace=.62,wspace=.14,height_ratios=[1,1,.26])
lines(fig.add_subplot(gs[0,0]),"agg_tok_s_steady","Throughput","all users added up, tokens per second, higher is better",lambda v:f"{v:.0f}")
lines(fig.add_subplot(gs[0,1]),"per_stream_decode_med_tok_s","Decode speed per user","what each person sees, tokens per second, higher is better",lambda v:f"{v:.0f}")
lines(fig.add_subplot(gs[1,0]),"ttft_med_s","Time to first token","seconds, lower is better",lambda v:f"{v:.2f}")
ax=fig.add_subplot(gs[1,1]); ks=sorted(set(po)&set(pn)); x=np.arange(len(ks)); w=.36
for off,d,c in((-w/2-.012,po,OLD),(w/2+.012,pn,NEW)):
    ax.bar(x+off,[d[k] for k in ks],w,color=c,zorder=3)
    for i,k in enumerate(ks): ax.text(i+off,d[k]+max(pn.values())*.025,f"{d[k]:,.0f}",ha="center",fontsize=14,color=T1 if c==NEW else T2,fontweight="bold" if c==NEW else "normal")
ax.set_xticks(x); ax.set_xticklabels([f"{k//1024}K prompt" for k in ks]); ax.set_ylim(0,max(pn.values())*1.16); ax.yaxis.set_major_formatter(lambda v,p:f"{v:,.0f}"); head(ax,"Prefill","reading a long prompt it has never seen, tokens per second, higher is better"); clean(ax)
if KN:
    ax=fig.add_subplot(gs[2,:]); ax.barh([1,0],[KO/1e6,KN/1e6],height=.62,color=[OLD,NEW],zorder=3); ax.set_yticks([]); ax.set_xticks([])
    for y,v,c in((1,KO,T2),(0,KN,T1)): ax.text(v/1e6+.06,y,f"{v/1e6:.1f}M tokens  ({v/1048576:.1f} chats at 1M context)",va="center",fontsize=14,color=c,fontweight="bold" if y==0 else "normal")
    ax.set_xlim(0,KN/1e6*1.42); ax.text(0,1.36,"KV cache",transform=ax.transAxes,fontsize=18,fontweight="bold"); ax.text(.092,1.36,"how much conversation it can hold in memory at once",transform=ax.transAxes,fontsize=13,color=T2)
    for s in ax.spines.values(): s.set_visible(False)
fig.text(.055,.955,"Mistral 5 Nano on ONE DGX Spark",fontsize=29,fontweight="bold")
fig.text(.055,.925,"Same model, same 30 real prompts, two setups",fontsize=16,color=T2)
def leg(fig,y,items,x=.055):
    for c,t in items:
        fig.text(x,y,"●",fontsize=20,color=c,va="center"); fig.text(x+.018,y,t,fontsize=16,color=T1,va="center"); x+=.018+len(t)*.0082+.02
leg(fig,.893,[(OLD,"vLLM + MTP (before)"),(NEW,"spark.cu + EAGLE-3 (now)")])
fig.text(.055,.022,"Tech2Wild, 12-28-2026. NemoChonk Nano 95B Derisked, temp 0, low reasoning, 600 token answers, every prompt cold. Engine: spark.cu by André Ginja.",fontsize=12,color=T2)
os.makedirs(OUT,exist_ok=True); fig.savefig(OUT+"/engines_overview.png"); plt.close(fig)
CATS=list(n[1]["summary"]); NM=dict(coding="Coding",reasoning="Reasoning",json="JSON",html="HTML",prose="Essays",narrative="Stories",summary="Summaries",format="Short format",sql="SQL",math="Math")
order=sorted(CATS,key=lambda c:n[1]["summary"][c]["decode_med_tok_s"]); y=np.arange(len(order)); h=.37
fig,ax=plt.subplots(figsize=(16,11),dpi=120); m=0
for off,d,c in((h/2+.015,o,OLD),(-h/2-.015,n,NEW)):
    v=[d[1]["summary"][k]["decode_med_tok_s"] for k in order]; m=max(m,*v); ax.barh(y+off,v,h,color=c,zorder=3)
    for yy,vv in zip(y,v): ax.text(vv+1.4,yy+off,f"{vv:.0f}",va="center",fontsize=15,color=T1 if c==NEW else T2,fontweight="bold" if c==NEW else "normal")
ax.set_yticks(y); ax.set_yticklabels([NM[c] for c in order],fontsize=17,color=T1); ax.set_xticks([]); ax.tick_params(length=0); ax.set_xlim(0,m*1.08)
for s in ax.spines.values(): s.set_visible(False)
fig.subplots_adjust(left=.13,right=.975,top=.83,bottom=.065)
fig.text(.03,.945,"Mistral 5 Nano: speed by prompt type",fontsize=29,fontweight="bold"); fig.text(.03,.91,"One DGX Spark, 1 user, decode tokens per second, higher is better",fontsize=16,color=T2)
leg(fig,.868,[(OLD,"vLLM + MTP (before)"),(NEW,"spark.cu + EAGLE-3 (now)")],.03)
fig.text(.03,.022,"Tech2Wild, 12-28-2026. 3 prompts per type, middle result shown. NemoChonk Nano 95B Derisked, temp 0, low reasoning.",fontsize=12,color=T2); fig.savefig(OUT+"/engines_prompt_types.png")
pick=lambda d:{c:{k:d[c][k] for k in("agg_tok_s_steady","per_stream_decode_med_tok_s","ttft_med_s","ttft_p90_s","auto_score","errors","n_requests")}|{"types":{t:d[c]["summary"][t]["decode_med_tok_s"] for t in CATS}} for c in sorted(d)}
json.dump({"vllm":pick(o),"sparkcu":pick(n),"prefill_vllm":po,"prefill_sparkcu":pn,"kv":[KO,KN]},open(OUT+"/compare.json","w"),indent=1)
