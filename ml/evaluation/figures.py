"""All figures are derived from the sealed cache and Phase 6 summaries."""
import os
import numpy as np
from sklearn.metrics import roc_curve,precision_recall_curve
from .final import cached,read,FINAL,DEST,REPORT,T,guard
os.environ.setdefault("MPLCONFIGDIR",str(DEST.parent.parent/"data/training_v1/mpl"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

TEAL,RED,BLUE = "#00756f","#bb4523","#364d87"
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"font.size":11,
                     "text.color":"#152c47","axes.labelcolor":"#152c47"})


def start(title):
    fig,ax = plt.subplots(figsize=(9,5.8))
    fig.subplots_adjust(top=.80,bottom=.18,left=.16,right=.94)
    fig.text(.07,.925,"BEHAVIOR X     /     FINAL HELD-OUT TEST     •     PHASE 7",color=TEAL,weight="bold",fontsize=10)
    fig.text(.07,.85,title,fontsize=18,weight="bold")
    ax.set_axisbelow(True)
    ax.grid(color="#e4ebf1")
    return fig,ax


def export(fig,name,note="25,215 unseen participants   •   247,818 genuine and 247,818 impostor comparisons"):
    fig.text(.07,.04,note,fontsize=9,color="#425977")
    path = DEST/(name+".png")
    with path.open("xb") as stream:
        fig.savefig(stream,format="png",dpi=220)
    plt.close(fig)
    guard()


def stages():
    r = read(REPORT/"xgb7.json")
    a,b = r["training"],r["validation"]
    return [a|a["at_validation_threshold"],b|b["points"]["balanced"],read(FINAL)["metrics"]]


def main():
    score,y,_,_ = cached()
    result = read(FINAL)
    m = result["metrics"]
    cm = np.array(result["matrix"])
    for norm in [False,True]:
        fig,ax = start("Decisions by actual class" if not norm else "Acceptance and rejection rates by class")
        ax.grid(False)
        share = cm/cm.sum(1)[:,None]
        ax.imshow(share,cmap="Blues",vmin=0,vmax=1,aspect="auto")
        for (i,j),v in np.ndenumerate(cm):
            txt = f"{share[i,j]:.2%}" if norm else f"{v:,}"
            ax.text(j,i,txt,ha="center",va="center",fontsize=24,weight="bold",color="white" if i==j else "#152c47")
        ax.set_xticks([0,1],["Rejected","Accepted"])
        ax.set_yticks([0,1],["Impostor","Genuine"])
        export(fig,"normalized" if norm else "confusion")
    f,t,h = roc_curve(y,score,drop_intermediate=False)
    pr,re,_ = precision_recall_curve(y,score)
    for kind in ["roc","pr"]:
        roc = kind=="roc"
        fig,ax = start(f"ROC curve   /   AUC {m['roc_auc']:.4f}" if roc else f"Precision–recall curve   /   AP {m['average_precision']:.4f}")
        ax.plot(f if roc else re,t if roc else pr,color=TEAL,lw=2.6)
        ax.plot([0,1],[0,1] if roc else [.5,.5],ls="--",color="#8596a7")
        ax.scatter(m["far"] if roc else m["recall"],m["recall"] if roc else m["precision"],color=RED,s=70,zorder=3,label="Frozen operating point")
        ax.set(xlabel="False acceptance rate" if roc else "Recall",ylabel="Genuine acceptance rate" if roc else "Precision",xlim=(0,1),ylim=(0,1.025))
        ax.legend(frameon=False,loc="lower right")
        export(fig,kind)
    fig,ax = start("Score distributions at the frozen threshold")
    for value,name,color in [(0,"Impostor",RED),(1,"Genuine",TEAL)]:
        ax.hist(score[y==value],bins=60,range=(0,1),density=True,color=color,alpha=.74,label=name)
    ax.axvline(T,color=BLUE,ls="--",label=f"Frozen cutoff {T:.5f}")
    ax.set(xlabel="Match score",ylabel="Density")
    ax.legend(frameon=False)
    export(fig,"scores")
    fig,ax = start("False acceptance and rejection by threshold")
    ax.plot(h[1:],f[1:],color=RED,label="FAR",lw=2.5)
    ax.plot(h[1:],1-t[1:],color=TEAL,label="FRR",lw=2.5)
    ax.axvline(T,color=BLUE,ls="--",label="Frozen threshold")
    ax.set(xlabel="Acceptance threshold",ylabel="Error rate",xlim=(0,1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(frameon=False)
    export(fig,"errors")
    fig,ax = start("How the frozen decision rule treats each class")
    for j,(name,rate) in enumerate([("Impostor",m["far"]),("Genuine",m["recall"])]):
        ax.barh(j,1-rate,color=BLUE,height=.48)
        ax.barh(j,rate,left=1-rate,color=TEAL,height=.48)
        ax.text((1-rate)/2,j,f"{1-rate:.1%}",ha="center",va="center",color="white")
        ax.text(1-rate/2,j,f"{rate:.1%}",ha="center",va="center",color="white")
    ax.set_yticks([0,1],["Impostor","Genuine"])
    ax.set(xlim=(0,1),ylim=(-.6,1.65),xlabel="Share of each class")
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(["Rejected","Accepted"],loc="upper center",frameon=False,ncol=2)
    export(fig,"threshold",f"Accept score ≥ {T}    •    Selected on validation before test access")
    fig,ax = start("Generalization across participant partitions")
    keys = ["roc_auc","balanced_accuracy","precision","recall","f1","specificity"]
    for j,(stage,name,color) in enumerate(zip(stages(),["Training","Validation","Final test"],[BLUE,RED,TEAL])):
        ax.scatter([stage[k] for k in keys],np.arange(6)+(j-1)*.2,label=name,color=color,s=52)
    ax.set_yticks(np.arange(6),["ROC-AUC","Balanced acc.","Precision","Recall","F1","Specificity"])
    ax.set(xlim=(.87,.98),xlabel="Metric value   ·   expanded scale")
    ax.legend(loc="upper right",frameon=False)
    export(fig,"generalization","Phase 6 development estimates and frozen Phase 7 evaluation   •   Same primary cutoff")
    fig,ax = start("Final performance with participant uncertainty")
    keys = ["roc_auc","average_precision","balanced_accuracy","precision","recall","f1","specificity","far","frr","eer"]
    ax.set_xlim(0,1.15)
    for j,key in enumerate(keys):
        a,b = result["ci95"][key]
        ax.barh(j,m[key],color=TEAL if j<7 else RED,height=.63)
        ax.plot([a,b],[j,j],color="#152c47",marker="|")
        ax.text(m[key]+.016,j,f"{m[key]:.2%}",va="center")
    ax.set_yticks(range(10),["ROC-AUC","Avg precision","Balanced acc.","Precision","Recall","F1","Specificity","FAR","FRR","EER"])
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    export(fig,"summary","95% percentile intervals   •   1,000 participant resamples   •   Lower is better for the three orange metrics")


if __name__=="__main__":
    main()
