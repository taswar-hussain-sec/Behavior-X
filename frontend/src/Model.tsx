import { useData, type Metrics } from "./api";
import { format, pct, Failure, Wait } from "./common";
import { PolicyComparison } from "./Policy";
import data from "./research.json";

const metrics: Record<string, string> = {
  accuracy: "Accuracy",
  balanced_accuracy: "Balanced accuracy",
  precision: "Precision",
  recall: "Recall",
  specificity: "Specificity",
  f1: "F1-score",
  roc_auc: "ROC-AUC",
  average_precision: "Average precision",
  far: "False accepts",
  frr: "False rejects",
  eer: "Equal error rate",
};
export function ModelMetricCard({
  name,
  n,
  interval,
}: {
  name: string;
  n: number;
  interval: [number, number];
}) {
  const render = (x: number) =>
    ["roc_auc", "average_precision"].includes(name) ? x.toFixed(5) : pct(x);
  return (
    <div className="panel stat">
      <span>{metrics[name]}</span>
      <strong>{render(n)}</strong>
      <small>95% CI · {interval.map(render).join(" – ")}</small>
    </div>
  );
}
export function ConfusionMatrix({ matrix }: { matrix: number[][] }) {
  return (
    <section className="panel stack">
      <h2>Final test decisions</h2>
      <table>
        <thead>
          <tr>
            <th>Actual</th>
            <th>Reject</th>
            <th>Accept</th>
          </tr>
        </thead>
        <tbody>
          {matrix.map((row, i) => (
            <tr key={i}>
              <th>{i ? "Genuine" : "Impostor"}</th>
              {row.map((n, j) => (
                <td
                  key={j}
                  className="mono"
                  style={{ background: i === j ? "#c7edce" : "#ffded8" }}
                >
                  {format(n)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
function Ranking({
  title,
  values,
}: {
  title: string;
  values: [string, number][];
}) {
  return (
    <section className="panel stack">
      <h2>{title}</h2>
      {values.map(([k, n]) => (
        <div className="rank" key={k}>
          <div className="between">
            <span>{k}</span>
            <span className="mono">{n.toFixed(4)}</span>
          </div>
          <meter min="0" max="1" value={n} aria-label={k} />
        </div>
      ))}
    </section>
  );
}
export default function Model() {
  const q = useData<Metrics>("/model/metrics");
  if (q.error) return <Failure message={q.error.message} retry={q.refetch} />;
  if (!q.data) return <Wait />;
  const m = q.data,
    t = m.final_test;
  const labels: Record<string, string> = {
    lr: "Logistic regression",
    lr_ind: "Logistic + indicators",
    hist: "Histogram boosting",
    xgb: "XGBoost · depth 5",
    xgb7: "XGBoost · depth 7",
    forest: "Random forest",
  };
  return (
    <div className="stack">
      <div className="stats">
        {[
          [data.events, "Validated keystrokes"],
          [
            m.training_participants +
              m.validation_participants +
              t.participants,
            "Eligible participants",
          ],
          [data.train + data.validation + t.comparisons, "Comparisons"],
          [m.features, "Behavioral features"],
        ].map(([n, label]) => (
          <div key={label} className="stat">
            {label}
            <strong>{format(Number(n))}</strong>
          </div>
        ))}
      </div>
      <section className="panel stack">
        <div className="pipeline">
          {[
            "Aalto keystrokes",
            "Timing features",
            "Five-sentence profile",
            "Probe comparison",
            m.algorithm + " · Depth " + m.max_depth,
          ].map((x) => (
            <b key={x}>{x}</b>
          ))}
        </div>
        <h2>{pct(t.metrics.accuracy)} final test accuracy · Balanced</h2>{" "}
        <span className="eyebrow">Frozen research model</span>
        <h2>
          {m.algorithm} · Gradient boosted trees · Depth {m.max_depth}
        </h2>
        <p>
          Five distinct typing attempts form a profile of medians and
          variability. Each probe yields {m.features} normalized timing
          differences. The frozen Balanced benchmark accepts at {t.threshold} or
          higher.
        </p>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Population</th>
                <th>Participants</th>
                <th>Comparisons</th>
              </tr>
            </thead>
            <tbody>
              {[
                ["Training", m.training_participants, data.train],
                ["Validation", m.validation_participants, data.validation],
                ["Final test", t.participants, t.comparisons],
                [
                  "Total",
                  m.training_participants +
                    m.validation_participants +
                    t.participants,
                  data.train + data.validation + t.comparisons,
                ],
              ].map(([k, a, b]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{format(+a)}</td>
                  <td>{format(+b)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <PolicyComparison points={m.operating_points} />
      <h2>Balanced held-out test · Participant bootstrap intervals</h2>
      <div className="stats">
        {Object.keys(metrics).map((k) => (
          <ModelMetricCard
            key={k}
            name={k}
            n={t.metrics[k]}
            interval={t.ci95[k]}
          />
        ))}
      </div>
      <div className="two">
        <ConfusionMatrix matrix={t.matrix} />
        <Ranking
          title="ROC-AUC by partition"
          values={[
            ["Training", data.train_auc],
            ["Validation", data.val_auc],
            ["Final test", t.metrics.roc_auc],
          ]}
        />
      </div>
      <div className="two">
        <Ranking
          title="Validation · Model ROC-AUC"
          values={Object.entries(m.validation)
            .sort((a, b) => b[1].roc_auc - a[1].roc_auc)
            .map(([k, v]) => [labels[k] ?? k, v.roc_auc])}
        />
        <div className="stack">
          <Ranking
            title="Validation · Enrollment ROC-AUC"
            values={[
              ["One sentence", data.one],
              ["Five sentences", data.five],
            ]}
          />
          <p>
            Matched logistic regression study · {format(data.common)} validation
            comparisons using absolute differences.
          </p>
        </div>
      </div>
      <h2>Published research figures</h2>
      <div className="two">
        {[
          ["roc", "Test ROC"],
          ["pr", "Test precision–recall"],
          ["errors", "Test FAR vs FRR"],
          ["importance", "Validation permutation importance"],
        ].map(([k, title]) => (
          <a
            className="panel stack"
            key={k}
            target="_blank"
            rel="noreferrer"
            href={"/research/" + k + ".png"}
          >
            <b>{title} ↗</b>
            <img loading="lazy" alt={title} src={"/research/" + k + ".png"} />
          </a>
        ))}
      </div>
      <p>
        Aalto 136M keystrokes · Dhakal et al., CHI 2018. Balanced random
        impostor trials differ from real deployment. Browser and cross-session
        reliability remain unverified. This is a university prototype,
        unsuitable for standalone access control.
      </p>
    </div>
  );
}
