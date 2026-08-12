import { useQuery } from "@tanstack/react-query";
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from "recharts";
import { dashboardApi } from "../api/resources";
import { formatCurrency } from "../lib/format";
import StatCard from "../components/StatCard";
import Card from "../components/Card";

export default function Dashboard() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["dashboard-summary"],
    queryFn: () => dashboardApi.summary().then((r) => r.data),
    refetchInterval: 60_000,
  });

  const today = new Date().toLocaleDateString("en-IN", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });

  return (
    <div>
      <div className="mb-8">
        <h1 className="font-display text-3xl text-[var(--ink)]">Dashboard</h1>
        <p className="text-sm text-[var(--ink-soft)] mt-1">{today}</p>
      </div>

      {isLoading && <p className="text-sm text-[var(--ink-soft)]">Loading ledger summary…</p>}
      {error && (
        <p className="text-sm text-[var(--brick)] bg-[var(--brick-soft)] rounded-md px-3 py-2">
          Couldn't load the dashboard. Is the backend running?
        </p>
      )}

      {data && (
        <>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4 mb-6">
            <StatCard label="Total Customers" value={data.total_customers} />
            <StatCard label="Active Loans" value={data.total_active_loans} />
            <StatCard
              label="Principal Disbursed"
              value={formatCurrency(data.total_principal_disbursed)}
            />
            <StatCard label="Money Collected" value={formatCurrency(data.total_collected)} />
            <StatCard label="Pending Amount" value={formatCurrency(data.total_pending)} accent />
            <StatCard label="Interest Earned" value={formatCurrency(data.interest_earned)} />
            <StatCard label="Today's Due" value={data.todays_due_count} />
            <StatCard label="This Week Due" value={data.this_week_due_count} />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <Card title="Overdue Customers" className="lg:col-span-1">
              <p className="font-figures text-4xl text-[var(--brick)]">
                {data.overdue_customers_count}
              </p>
              <p className="text-sm text-[var(--ink-soft)] mt-2">
                {data.overdue_customers_count === 0
                  ? "No customers are currently overdue."
                  : "Customers with at least one loan past its due date."}
              </p>
            </Card>

            <Card title="Collection Rate" className="lg:col-span-1">
              <div className="flex items-center gap-5">
                <div style={{ width: 110, height: 110 }}>
                  <ResponsiveContainer>
                    <PieChart>
                      <Pie
                        data={[
                          { name: "Collected", value: data.collection_rate_percent },
                          { name: "Pending", value: 100 - data.collection_rate_percent },
                        ]}
                        dataKey="value"
                        innerRadius={32}
                        outerRadius={50}
                        startAngle={90}
                        endAngle={-270}
                        stroke="none"
                      >
                        <Cell fill="var(--ledger-green)" />
                        <Cell fill="var(--paper-line)" />
                      </Pie>
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div>
                  <p className="font-figures text-3xl text-[var(--ink)]">
                    {data.collection_rate_percent}%
                  </p>
                  <p className="text-xs text-[var(--ink-soft)]">of total expected collected</p>
                </div>
              </div>
            </Card>

            <Card title="Pending vs Collected" className="lg:col-span-1">
              <div style={{ width: "100%", height: 130 }}>
                <ResponsiveContainer>
                  <PieChart>
                    <Pie
                      data={[
                        { name: "Collected", value: data.total_collected },
                        { name: "Pending", value: data.total_pending },
                      ]}
                      dataKey="value"
                      innerRadius={0}
                      outerRadius={55}
                      stroke="none"
                    >
                      <Cell fill="var(--ledger-green)" />
                      <Cell fill="var(--brass)" />
                    </Pie>
                    <Tooltip formatter={(v) => formatCurrency(v)} />
                    <Legend
                      verticalAlign="bottom"
                      height={20}
                      iconType="circle"
                      wrapperStyle={{ fontSize: 12 }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
