"""Derive the detailed tables directly from the frozen machine-readable results."""
import json
from .data import c,REPORT


def tables():
    summary = json.loads((c.REPORTS/"model_comparison.json").read_text())
    r = summary["candidates"]
    with (c.REPORTS/"validation"/"README.md").open("w") as out:
        def line(*values):
            print(*values,file=out)
        line("# Development results\n\nGenuine is positive. All rates are fractions. Confusion counts use TN, FP, FN, TP order. Each training row below uses the threshold selected on validation. Scores are uncalibrated.\n")
        line("## Candidates and controlled studies\n")
        line("| Run | Train rows | Validation rows | Train AUC | Validation AUC | Train AP | Validation AP | Train EER | Validation EER | Train BA | Validation BA |")
        line("|---|"+"---:|"*10)
        for k,v in r.items():
            a,b = v["training"],v["validation"]
            line(f"| {k} | {a['n']:,} | {b['n']:,} | {a['roc_auc']:.6f} | {b['roc_auc']:.6f} | {a['average_precision']:.6f} | {b['average_precision']:.6f} | {a['eer']:.6f} | {b['eer']:.6f} | {a['at_validation_threshold']['balanced_accuracy']:.6f} | {b['points']['balanced']['balanced_accuracy']:.6f} |")
        line("\n## Resource benchmarks\n\nSingle and 1,024-row batch times are medians of 25 warmed calls, excluding construction of the comparison vector. Validation duration includes scoring and metric calculation.\n")
        line("| Run | Fit s | Validation s | Single ms | Batch ms | Peak MiB | CPU % | Bytes | Reload max error |")
        line("|---|"+"---:|"*8)
        for k,v in r.items():
            z=v["resources"]
            line(f"| {k} | {v['fit_s']:.3f} | {v['validation_s']:.3f} | {v['latency_ms']:.4f} | {v['batch1024_ms']:.3f} | {z['peak_process_tree_bytes']/2**20:.1f} | {z['cpu_pct']:.1f} | {v['model_bytes']:,} | {v['reload_max_error']:.2g} |")
        line("\n## Training-only resource pilots\n\n| Run | Fit s | Peak MiB | CPU % | Bytes | Linear fit projection s |\n|---|---:|---:|---:|---:|---:|")
        for k in summary["primary"][:4]:
            v=json.loads((REPORT/f"pilot_{k}.json").read_text())
            z=json.loads((REPORT/f"pilot_{k}_resources.json").read_text())
            line(f"| {k} | {v['seconds']:.3f} | {z['peak_process_tree_bytes']/2**20:.1f} | {z['cpu_pct']:.1f} | {v['model_bytes']:,} | {v['projected_seconds']:.2f} |")
        for k,v in r.items():
            line(f"\n## {k}\n\n[Parameters, warnings and exact metrics](../training/{k}.json)\n")
            line("| Point | Threshold | Accuracy | Balanced | Precision | Recall | Specificity | F1 | FAR | FRR | TN / FP / FN / TP |")
            line("|---|"+"---:|"*10)
            points = v["validation"]["points"] | {"training":v["training"]["at_validation_threshold"]}
            for label,pt in points.items():
                values = [pt[i] for i in "threshold accuracy balanced_accuracy precision recall specificity f1 far frr".split()]
                line("| "+label+" | "+" | ".join(f"{x:.8f}" if x is not None else "undefined" for x in values)+" | "+" / ".join(str(i) for row in pt["matrix"] for i in row)+" |")
        line("\n## Figures\n")
        for name in "comparison confusion roc pr errors scores importance fit_time model_size".split():
            line(f"- [{name}]({name}.png)")


if __name__=="__main__":
    tables()
