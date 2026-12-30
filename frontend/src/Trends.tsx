import {
  ComposedChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
} from "recharts";
import { useData, type Page } from "./api";
import { Failure, Wait, pct } from "./common";
export default function Trends({ total, yes }: { total: number; yes: number }) {
  const q = useData<Page>("/history?limit=100");
  if (q.error) return <Failure message={q.error.message} retry={q.refetch} />;
  if (!q.data) return <Wait />;
  const bins = new Map<
    string,
    { day: string; Accepted: number; Rejected: number }
  >();
  const rows = q.data.items.slice().reverse();
  for (const r of rows) {
    const day = new Date(r.timestamp * 1000).toLocaleDateString();
    const bin = bins.get(day) ?? { day, Accepted: 0, Rejected: 0 };
    bin[r.accepted ? "Accepted" : "Rejected"]++;
    bins.set(day, bin);
  }
  const single = bins.size === 1;
  const series = single
    ? rows.map((r, i) => ({
        day: String(i + 1),
        Accepted: r.accepted ? r.score : null,
        Rejected: r.accepted ? null : r.score,
      }))
    : Array.from(bins.values());
  return (
    <div className="two">
      <section className="panel stack">
        <h2>Verification trend</h2>
        <small>
          {single
            ? "Match score by attempt · Latest"
            : "Daily counts · Active dates in latest"}{" "}
          {q.data.items.length}{" "}
          {q.data.items.length === 1 ? "attempt" : "attempts"}
        </small>
        <ResponsiveContainer
          className="overflow-hidden"
          width="100%"
          height={185}
        >
          <ComposedChart data={series}>
            <XAxis dataKey="day" tick={{ fill: "#53665a", fontSize: 11 }} />
            <YAxis
              allowDecimals={single}
              domain={single ? [0, 1] : undefined}
              width={49}
              tick={{ fill: "#53665a" }}
            />
            <Tooltip
              formatter={(value) =>
                single ? Number(value).toFixed(4) : String(value)
              }
              contentStyle={{ backgroundColor: "#fff" }}
            />
            <Bar
              dataKey="Accepted"
              stackId="decisions"
              fill="#10352b"
              maxBarSize={48}
              isAnimationActive={false}
            />
            <Bar
              dataKey="Rejected"
              stackId="decisions"
              fill="#d65343"
              maxBarSize={48}
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </section>
      <section className="panel stack">
        <h2>Decision distribution</h2>
        <div className="flex items-center flex-wrap gap-4">
          <PieChart width={156} height={156}>
            <Pie
              data={[
                { name: "Accepted", count: yes, fill: "#20835F" },
                { name: "Rejected", count: total - yes, fill: "#D65343" },
              ]}
              dataKey="count"
              innerRadius={54}
              outerRadius={74}
              stroke="none"
              isAnimationActive={false}
            />
          </PieChart>
          <div>
            <div className="good">Accepted {pct(yes / total)}</div>
            <div className="bad">Rejected {pct(1 - yes / total)}</div>
          </div>
        </div>
        <small>Local decisions only. Ground truth is unknown.</small>
      </section>
    </div>
  );
}
