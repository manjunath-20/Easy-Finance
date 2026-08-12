import { useQuery } from "@tanstack/react-query";
import { eventsApi } from "../api/resources";
import { formatDateTime } from "../lib/format";
import Card from "../components/Card";

const ACTION_LABELS = {
  "customer.created": "Customer added",
  "customer.updated": "Customer edited",
  "customer.deleted": "Customer deactivated",
  "loan.created": "Loan created",
  "loan.updated": "Loan edited",
  "loan.cancelled": "Loan cancelled",
  "loan.closed": "Loan closed",
  "payment.received": "Payment received",
  "payment.reversed": "Payment reversed",
  "user.login": "Logged in",
  "user.bootstrapped": "Admin account created",
};

export default function AuditLog() {
  const { data: events, isLoading } = useQuery({
    queryKey: ["events"],
    queryFn: () => eventsApi.list({ limit: 200 }).then((r) => r.data),
  });

  return (
    <div>
      <div className="mb-6">
        <h1 className="font-display text-3xl text-[var(--ink)]">Audit Log</h1>
        <p className="text-sm text-[var(--ink-soft)] mt-1">
          Every action taken in the ledger, permanently recorded. Nothing here can be edited or
          deleted.
        </p>
      </div>

      <Card>
        {isLoading && <p className="text-sm text-[var(--ink-soft)]">Loading…</p>}
        {!isLoading && events?.length === 0 && (
          <p className="text-sm text-[var(--ink-soft)]">No events recorded yet.</p>
        )}
        <div className="divide-y divide-[var(--paper-line)]">
          {events?.map((e) => (
            <div key={e.id} className="py-3 flex items-start justify-between gap-4">
              <div>
                <p className="text-sm text-[var(--ink)]">
                  <span className="font-medium">{e.username || "system"}</span>{" "}
                  {ACTION_LABELS[e.action] || e.action}
                </p>
                <p className="text-xs text-[var(--ink-soft)] font-figures mt-0.5">
                  {e.entity_type} · {e.entity_id.slice(0, 8)}
                </p>
              </div>
              <span className="text-xs font-figures text-[var(--ink-soft)] whitespace-nowrap">
                {formatDateTime(e.timestamp)}
              </span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}
