import { readFileSync, writeFileSync, copyFileSync } from "node:fs";
const r = JSON.parse(
  readFileSync("../reports/model_comparison.json", "utf8"),
).candidates;
const { training: t, validation: v } = r.xgb7;
const stats = {
  events: JSON.parse(
    readFileSync("../reports/preprocessing_summary.json", "utf8"),
  ).totals.valid,
  train: t.n,
  validation: v.n,
  train_auc: t.roc_auc,
  val_auc: v.roc_auc,
  one: r.lr_one.validation.roc_auc,
  five: r.lr_five.validation.roc_auc,
  common: r.lr_one.validation.n,
};
writeFileSync("src/research.json", JSON.stringify(stats, null, 2));
for (const plot of ["roc", "pr", "errors", "importance"]) {
  const folder = plot === "importance" ? "validation" : "evaluation";
  copyFileSync(
    "../reports/" + folder + "/" + plot + ".png",
    "public/research/" + plot + ".png",
  );
}
