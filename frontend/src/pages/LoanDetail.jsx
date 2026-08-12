import { useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Undo2, Printer } from "lucide-react";
import { loansApi, paymentsApi, customersApi } from "../api/resources";
import { apiErrorMessage } from "../api/client";
import Card from "../components/Card";
import Stamp from "../components/Stamp";
import Modal from "../components/Modal";
import { Button, Field, Input, Select, Textarea } from "../components/Form";
import {
  formatCurrency,
  formatDate,
  formatDateTime,
  LOAN_STATUS_STYLES,
  INTEREST_TYPE_LABELS,
  INSTALLMENT_TYPE_LABELS,
} from "../lib/format";

const emptyPayment = {
  amount: "",
  payment_date: new Date().toISOString().slice(0, 10),
  payment_mode: "cash",
  collector: "",
  remarks: "",
};

export default function LoanDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [payModalOpen, setPayModalOpen] = useState(false);
  const [payForm, setPayForm] = useState(emptyPayment);
  const [payError, setPayError] = useState("");
  const [justRecorded, setJustRecorded] = useState(null);
  const [reverseTarget, setReverseTarget] = useState(null);
  const [reverseReason, setReverseReason] = useState("");
  const [printingId, setPrintingId] = useState(null);

  async function handlePrintReceipt(payment) {
    setPrintingId(payment.id);
    try {
      const res = await paymentsApi.receiptUrl(payment.id);
      const blobUrl = URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      window.open(blobUrl, "_blank");
    } catch (err) {
      alert("Could not generate the receipt. Please try again.");
    } finally {
      setPrintingId(null);
    }
  }

  const { data: loan, isLoading: loanLoading } = useQuery({
    queryKey: ["loan", id],
    queryFn: () => loansApi.get(id).then((r) => r.data),
  });

  const { data: customer } = useQuery({
    queryKey: ["customer", loan?.customer_id],
    queryFn: () => customersApi.get(loan.customer_id).then((r) => r.data),
    enabled: !!loan,
  });

  const { data: balance } = useQuery({
    queryKey: ["loan-balance", id],
    queryFn: () => loansApi.balance(id).then((r) => r.data),
  });

  const { data: payments } = useQuery({
    queryKey: ["payments", id],
    queryFn: () => paymentsApi.history(id).then((r) => r.data),
  });

  function invalidateAll() {
    queryClient.invalidateQueries({ queryKey: ["loan-balance", id] });
    queryClient.invalidateQueries({ queryKey: ["payments", id] });
    queryClient.invalidateQueries({ queryKey: ["loan", id] });
  }

  const payMutation = useMutation({
    mutationFn: (data) =>
      paymentsApi.create({ ...data, loan_id: id, amount: Number(data.amount) }),
    onSuccess: (res) => {
      invalidateAll();
      setPayModalOpen(false);
      setPayForm(emptyPayment);
      setJustRecorded(res.data);
    },
    onError: (err) => setPayError(apiErrorMessage(err, "Could not record payment.")),
  });

  const reverseMutation = useMutation({
    mutationFn: ({ paymentId, reason }) => paymentsApi.reverse(paymentId, reason),
    onSuccess: () => {
      invalidateAll();
      setReverseTarget(null);
      setReverseReason("");
    },
  });

  function handlePaySubmit(e) {
    e.preventDefault();
    setPayError("");
    payMutation.mutate(payForm);
  }

  if (loanLoading) return <p className="text-sm text-[var(--ink-soft)]">Loading loan…</p>;
  if (!loan) return <p className="text-sm text-[var(--brick)]">Loan not found.</p>;

  return (
    <div>
      <button
        onClick={() => navigate(-1)}
        className="flex items-center gap-1.5 text-sm text-[var(--ink-soft)] hover:text-[var(--ink)] mb-5 cursor-pointer"
      >
        <ArrowLeft size={15} /> Back
      </button>

      <div className="flex items-start justify-between mb-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="font-display text-3xl text-[var(--ink)] font-figures">
              {loan.loan_number}
            </h1>
            <Stamp label={loan.status} styles={LOAN_STATUS_STYLES[loan.status]} />
          </div>
          {customer && (
            <Link
              to={`/customers/${customer.id}`}
              className="text-sm text-[var(--ledger-green)] hover:underline mt-1 inline-block"
            >
              {customer.name} · {customer.customer_code}
            </Link>
          )}
        </div>
        {loan.status !== "cancelled" && loan.status !== "closed" && (
          <Button onClick={() => setPayModalOpen(true)}>Receive payment</Button>
        )}
      </div>

      {justRecorded && (
        <div className="flex items-center justify-between bg-[var(--ledger-green-dim)] border border-[var(--ledger-green)]/30 rounded-md px-4 py-3 mb-5">
          <p className="text-sm text-[var(--ledger-green)]">
            Payment {justRecorded.receipt_number} recorded for {formatCurrency(justRecorded.amount)}.
          </p>
          <div className="flex items-center gap-2">
            <Button variant="secondary" onClick={() => handlePrintReceipt(justRecorded)}>
              <Printer size={15} /> Print receipt
            </Button>
            <button
              onClick={() => setJustRecorded(null)}
              className="text-[var(--ink-soft)] hover:text-[var(--ink)] text-sm cursor-pointer px-2"
            >
              Dismiss
            </button>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 mb-5">
        <Card title="Loan terms">
          <dl className="text-sm space-y-2.5">
            <Row label="Principal" value={formatCurrency(loan.principal)} mono />
            <Row label="Interest" value={INTEREST_TYPE_LABELS[loan.interest_type]} />
            <Row
              label="Rate"
              value={
                loan.interest_type === "interest_free"
                  ? "—"
                  : `${loan.interest_rate}% ${loan.interest_type === "monthly" ? "/ month" : "/ annum"}`
              }
              mono
            />
            <Row label="Loan date" value={formatDate(loan.loan_date)} mono />
            <Row label="Due date" value={formatDate(loan.due_date)} mono />
            <Row label="Installments" value={INSTALLMENT_TYPE_LABELS[loan.installment_type]} />
            <Row label="Penalty" value={`${loan.penalty_rate_percent}% / month overdue`} mono />
            {loan.purpose && <Row label="Purpose" value={loan.purpose} />}
            {loan.security && <Row label="Security" value={loan.security} />}
          </dl>
        </Card>

        <Card title="Balance (as of today)" className="lg:col-span-2">
          {!balance ? (
            <p className="text-sm text-[var(--ink-soft)]">Calculating…</p>
          ) : (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 mb-4">
                <Balance label="Interest accrued" value={balance.interest_accrued} />
                <Balance label="Penalty accrued" value={balance.penalty_accrued} warn={balance.penalty_accrued > 0} />
                <Balance label="Total paid" value={balance.total_paid} />
                <Balance label="Principal paid" value={balance.principal_paid} />
                <Balance label="Outstanding principal" value={balance.outstanding_principal} />
                <Balance
                  label="Outstanding total"
                  value={balance.outstanding_total}
                  emphasize
                  warn={balance.is_overdue}
                />
              </div>
              {balance.is_overdue && (
                <p className="text-sm text-[var(--brick)] bg-[var(--brick-soft)] rounded-md px-3 py-2 inline-block">
                  Overdue by {balance.days_overdue} day{balance.days_overdue === 1 ? "" : "s"}
                </p>
              )}
              {!balance.is_overdue && balance.outstanding_total <= 0 && (
                <p className="text-sm text-[var(--ledger-green)] bg-[var(--ledger-green-dim)] rounded-md px-3 py-2 inline-block">
                  Fully paid
                </p>
              )}
            </>
          )}
        </Card>
      </div>

      <Card title="Payment history">
        {payments?.length === 0 && (
          <p className="text-sm text-[var(--ink-soft)]">No payments recorded yet.</p>
        )}
        <div className="space-y-2">
          {payments?.map((p) => (
            <div
              key={p.id}
              className={`flex items-center justify-between p-3 rounded-md border ${
                p.is_reversed
                  ? "border-[var(--paper-line)] opacity-50"
                  : "border-[var(--paper-line)]"
              }`}
            >
              <div>
                <p className="font-figures text-sm text-[var(--ink)]">
                  {p.receipt_number}
                  {p.is_reversed && (
                    <span className="ml-2 text-xs text-[var(--brick)] font-sans">(reversed)</span>
                  )}
                </p>
                <p className="text-xs text-[var(--ink-soft)] mt-0.5">
                  {formatDate(p.payment_date)} · {p.payment_mode.replace("_", " ")}
                  {p.collector && ` · collected by ${p.collector}`}
                </p>
                {p.remarks && <p className="text-xs text-[var(--ink-soft)] mt-0.5">{p.remarks}</p>}
              </div>
              <div className="flex items-center gap-4">
                <div className="text-right">
                  <p className="font-figures text-sm text-[var(--ink)]">{formatCurrency(p.amount)}</p>
                  <p className="text-xs text-[var(--ink-soft)] font-figures">
                    P {formatCurrency(p.principal_component)} · I {formatCurrency(p.interest_component)}
                    {p.penalty_component > 0 && ` · Pen ${formatCurrency(p.penalty_component)}`}
                  </p>
                </div>
                <button
                  onClick={() => handlePrintReceipt(p)}
                  disabled={printingId === p.id}
                  className="text-[var(--ink-soft)] hover:text-[var(--ledger-green)] cursor-pointer disabled:opacity-50"
                  title="Print receipt"
                >
                  <Printer size={16} />
                </button>
                {!p.is_reversed && (
                  <button
                    onClick={() => setReverseTarget(p)}
                    className="text-[var(--ink-soft)] hover:text-[var(--brick)] cursor-pointer"
                    title="Reverse this payment"
                  >
                    <Undo2 size={16} />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </Card>

      {/* Receive payment modal */}
      <Modal open={payModalOpen} onClose={() => setPayModalOpen(false)} title="Receive payment">
        <form onSubmit={handlePaySubmit} className="space-y-4">
          <Field label="Amount (₹)">
            <Input
              type="number"
              min="0.01"
              step="0.01"
              autoFocus
              required
              value={payForm.amount}
              onChange={(e) => setPayForm((f) => ({ ...f, amount: e.target.value }))}
            />
          </Field>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Payment date">
              <Input
                type="date"
                required
                value={payForm.payment_date}
                onChange={(e) => setPayForm((f) => ({ ...f, payment_date: e.target.value }))}
              />
            </Field>
            <Field label="Mode">
              <Select
                value={payForm.payment_mode}
                onChange={(e) => setPayForm((f) => ({ ...f, payment_mode: e.target.value }))}
              >
                <option value="cash">Cash</option>
                <option value="bank_transfer">Bank transfer</option>
                <option value="upi">UPI</option>
                <option value="cheque">Cheque</option>
                <option value="other">Other</option>
              </Select>
            </Field>
          </div>
          <Field label="Collector">
            <Input
              value={payForm.collector}
              onChange={(e) => setPayForm((f) => ({ ...f, collector: e.target.value }))}
            />
          </Field>
          <Field label="Remarks">
            <Textarea
              rows={2}
              value={payForm.remarks}
              onChange={(e) => setPayForm((f) => ({ ...f, remarks: e.target.value }))}
            />
          </Field>

          {payError && (
            <p className="text-sm text-[var(--brick)] bg-[var(--brick-soft)] rounded-md px-3 py-2">
              {payError}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="ghost" onClick={() => setPayModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={payMutation.isPending}>
              {payMutation.isPending ? "Recording…" : "Record payment"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Reverse payment modal */}
      <Modal
        open={!!reverseTarget}
        onClose={() => setReverseTarget(null)}
        title={`Reverse ${reverseTarget?.receipt_number ?? ""}`}
      >
        <p className="text-sm text-[var(--ink-soft)] mb-4">
          This payment stays visible in history marked as reversed — it is never deleted. The
          balance will be recalculated as if this payment hadn't happened.
        </p>
        <Field label="Reason">
          <Textarea
            rows={2}
            required
            value={reverseReason}
            onChange={(e) => setReverseReason(e.target.value)}
            placeholder="e.g. Entered by mistake, wrong loan"
          />
        </Field>
        <div className="flex justify-end gap-2 pt-4">
          <Button type="button" variant="ghost" onClick={() => setReverseTarget(null)}>
            Cancel
          </Button>
          <Button
            variant="danger"
            disabled={!reverseReason || reverseMutation.isPending}
            onClick={() =>
              reverseMutation.mutate({ paymentId: reverseTarget.id, reason: reverseReason })
            }
          >
            {reverseMutation.isPending ? "Reversing…" : "Reverse payment"}
          </Button>
        </div>
      </Modal>
    </div>
  );
}

function Row({ label, value, mono }) {
  return (
    <div className="flex justify-between">
      <dt className="text-[var(--ink-soft)]">{label}</dt>
      <dd className={mono ? "font-figures text-[var(--ink)]" : "text-[var(--ink)]"}>{value}</dd>
    </div>
  );
}

function Balance({ label, value, emphasize, warn }) {
  return (
    <div>
      <p className="text-xs uppercase tracking-wide text-[var(--ink-soft)] mb-1">{label}</p>
      <p
        className={`font-figures ${emphasize ? "text-xl" : "text-base"} ${
          warn ? "text-[var(--brick)]" : "text-[var(--ink)]"
        }`}
      >
        {formatCurrency(value)}
      </p>
    </div>
  );
}
