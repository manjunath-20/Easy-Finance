import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { loansApi } from "../api/resources";
import Stamp from "../components/Stamp";
import { Select } from "../components/Form";
import { formatCurrency, formatDate, LOAN_STATUS_STYLES, INTEREST_TYPE_LABELS } from "../lib/format";

export default function Loans() {
  const [statusFilter, setStatusFilter] = useState("");
  const navigate = useNavigate();

  const { data: loans, isLoading } = useQuery({
    queryKey: ["loans", { status: statusFilter }],
    queryFn: () => loansApi.list(undefined, statusFilter || undefined).then((r) => r.data),
  });

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="font-display text-3xl text-[var(--ink)]">Loans</h1>
          <p className="text-sm text-[var(--ink-soft)] mt-1">
            {loans?.length ?? 0} loan{loans?.length === 1 ? "" : "s"}
          </p>
        </div>
        <Select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-44"
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="overdue">Overdue</option>
          <option value="closed">Closed</option>
          <option value="cancelled">Cancelled</option>
        </Select>
      </div>

      <div className="bg-[var(--paper-raised)] border border-[var(--paper-line)] rounded-md overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--paper-line)] text-left text-xs uppercase tracking-wide text-[var(--ink-soft)]">
              <th className="px-5 py-3 font-medium">Loan #</th>
              <th className="px-5 py-3 font-medium">Principal</th>
              <th className="px-5 py-3 font-medium">Interest</th>
              <th className="px-5 py-3 font-medium">Loan Date</th>
              <th className="px-5 py-3 font-medium">Due Date</th>
              <th className="px-5 py-3 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr>
                <td colSpan={6} className="px-5 py-6 text-center text-[var(--ink-soft)]">
                  Loading…
                </td>
              </tr>
            )}
            {!isLoading && loans?.length === 0 && (
              <tr>
                <td colSpan={6} className="px-5 py-8 text-center text-[var(--ink-soft)]">
                  No loans match this filter.
                </td>
              </tr>
            )}
            {loans?.map((loan) => (
              <tr
                key={loan.id}
                onClick={() => navigate(`/loans/${loan.id}`)}
                className="border-b border-[var(--paper-line)] last:border-0 hover:bg-[var(--ledger-green-dim)]/40 cursor-pointer transition-colors"
              >
                <td className="px-5 py-3 font-figures text-[var(--ink)]">{loan.loan_number}</td>
                <td className="px-5 py-3 font-figures">{formatCurrency(loan.principal)}</td>
                <td className="px-5 py-3 text-[var(--ink-soft)]">
                  {INTEREST_TYPE_LABELS[loan.interest_type]}
                </td>
                <td className="px-5 py-3 font-figures">{formatDate(loan.loan_date)}</td>
                <td className="px-5 py-3 font-figures">{formatDate(loan.due_date)}</td>
                <td className="px-5 py-3">
                  <Stamp label={loan.status} styles={LOAN_STATUS_STYLES[loan.status]} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
