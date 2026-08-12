import { useState } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Plus, Phone, MapPin, User as UserIcon } from "lucide-react";
import { customersApi, loansApi } from "../api/resources";
import { apiErrorMessage } from "../api/client";
import Card from "../components/Card";
import Stamp from "../components/Stamp";
import Modal from "../components/Modal";
import { Button, Field, Input, Select } from "../components/Form";
import {
  formatCurrency,
  formatDate,
  CUSTOMER_STATUS_STYLES,
  LOAN_STATUS_STYLES,
  INTEREST_TYPE_LABELS,
} from "../lib/format";

const emptyLoan = {
  principal: "",
  interest_type: "monthly",
  interest_rate: "",
  loan_date: new Date().toISOString().slice(0, 10),
  due_date: "",
  installment_type: "monthly",
  purpose: "",
  security: "",
  penalty_rate_percent: "2",
};

export default function CustomerDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [loanModalOpen, setLoanModalOpen] = useState(false);
  const [loanForm, setLoanForm] = useState(emptyLoan);
  const [loanError, setLoanError] = useState("");

  const { data: customer, isLoading } = useQuery({
    queryKey: ["customer", id],
    queryFn: () => customersApi.get(id).then((r) => r.data),
  });

  const { data: loans } = useQuery({
    queryKey: ["loans", { customerId: id }],
    queryFn: () => loansApi.list(id).then((r) => r.data),
  });

  const createLoanMutation = useMutation({
    mutationFn: (data) =>
      loansApi.create({
        ...data,
        customer_id: id,
        principal: Number(data.principal),
        interest_rate: Number(data.interest_rate),
        penalty_rate_percent: Number(data.penalty_rate_percent),
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["loans", { customerId: id }] });
      setLoanModalOpen(false);
      setLoanForm(emptyLoan);
    },
    onError: (err) => setLoanError(apiErrorMessage(err, "Could not create loan.")),
  });

  function handleLoanSubmit(e) {
    e.preventDefault();
    setLoanError("");
    createLoanMutation.mutate(loanForm);
  }

  function updateLoanField(field, value) {
    setLoanForm((f) => ({ ...f, [field]: value }));
  }

  if (isLoading) return <p className="text-sm text-[var(--ink-soft)]">Loading customer…</p>;
  if (!customer) return <p className="text-sm text-[var(--brick)]">Customer not found.</p>;

  return (
    <div>
      <button
        onClick={() => navigate("/customers")}
        className="flex items-center gap-1.5 text-sm text-[var(--ink-soft)] hover:text-[var(--ink)] mb-5 cursor-pointer"
      >
        <ArrowLeft size={15} /> Back to customers
      </button>

      <div className="flex items-start justify-between mb-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="font-display text-3xl text-[var(--ink)]">{customer.name}</h1>
            <Stamp label={customer.status} styles={CUSTOMER_STATUS_STYLES[customer.status]} />
          </div>
          <p className="text-sm font-figures text-[var(--ink-soft)] mt-1">
            {customer.customer_code}
          </p>
        </div>
        <Button onClick={() => setLoanModalOpen(true)}>
          <Plus size={16} /> New loan
        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card title="Customer details" className="lg:col-span-1">
          <div className="space-y-3 text-sm">
            <div className="flex items-center gap-2 text-[var(--ink)]">
              <Phone size={14} className="text-[var(--ink-soft)]" />
              {customer.phone || "—"}
              {customer.alternate_phone && (
                <span className="text-[var(--ink-soft)]">/ {customer.alternate_phone}</span>
              )}
            </div>
            <div className="flex items-center gap-2 text-[var(--ink)]">
              <MapPin size={14} className="text-[var(--ink-soft)]" />
              {customer.village || "—"}
            </div>
            <div className="flex items-center gap-2 text-[var(--ink)]">
              <UserIcon size={14} className="text-[var(--ink-soft)]" />
              {customer.father_husband_name || "—"}
            </div>
            <div className="pt-2 border-t border-[var(--paper-line)] space-y-1.5">
              <p>
                <span className="text-[var(--ink-soft)]">Address: </span>
                {customer.address || "—"}
              </p>
              <p>
                <span className="text-[var(--ink-soft)]">Occupation: </span>
                {customer.occupation || "—"}
              </p>
              <p className="font-figures">
                <span className="text-[var(--ink-soft)] font-sans">Aadhaar: </span>
                {customer.aadhaar || "—"}
              </p>
              <p className="font-figures">
                <span className="text-[var(--ink-soft)] font-sans">PAN: </span>
                {customer.pan || "—"}
              </p>
            </div>
            {customer.notes && (
              <div className="pt-2 border-t border-[var(--paper-line)]">
                <p className="text-[var(--ink-soft)] mb-1">Notes</p>
                <p>{customer.notes}</p>
              </div>
            )}
          </div>
        </Card>

        <Card title="Loans" className="lg:col-span-2">
          {loans?.length === 0 && (
            <p className="text-sm text-[var(--ink-soft)]">No loans yet for this customer.</p>
          )}
          <div className="space-y-2">
            {loans?.map((loan) => (
              <Link
                key={loan.id}
                to={`/loans/${loan.id}`}
                className="flex items-center justify-between p-3 rounded-md border border-[var(--paper-line)] hover:bg-[var(--ledger-green-dim)]/40 transition-colors"
              >
                <div>
                  <p className="font-figures text-sm text-[var(--ink)]">{loan.loan_number}</p>
                  <p className="text-xs text-[var(--ink-soft)] mt-0.5">
                    {INTEREST_TYPE_LABELS[loan.interest_type]} · Due {formatDate(loan.due_date)}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-figures text-sm text-[var(--ink)]">
                    {formatCurrency(loan.principal)}
                  </span>
                  <Stamp label={loan.status} styles={LOAN_STATUS_STYLES[loan.status]} />
                </div>
              </Link>
            ))}
          </div>
        </Card>
      </div>

      <Modal open={loanModalOpen} onClose={() => setLoanModalOpen(false)} title="New loan">
        <form onSubmit={handleLoanSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Principal (₹)">
              <Input
                type="number"
                min="0"
                step="0.01"
                required
                value={loanForm.principal}
                onChange={(e) => updateLoanField("principal", e.target.value)}
              />
            </Field>
            <Field label="Interest type">
              <Select
                value={loanForm.interest_type}
                onChange={(e) => updateLoanField("interest_type", e.target.value)}
              >
                {Object.entries(INTEREST_TYPE_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </Select>
            </Field>
            <Field
              label={
                loanForm.interest_type === "monthly"
                  ? "Interest rate (% per month)"
                  : "Interest rate (% per annum)"
              }
            >
              <Input
                type="number"
                min="0"
                step="0.01"
                required={loanForm.interest_type !== "interest_free"}
                disabled={loanForm.interest_type === "interest_free"}
                value={loanForm.interest_rate}
                onChange={(e) => updateLoanField("interest_rate", e.target.value)}
              />
            </Field>
            <Field label="Penalty (% per month overdue)">
              <Input
                type="number"
                min="0"
                step="0.01"
                value={loanForm.penalty_rate_percent}
                onChange={(e) => updateLoanField("penalty_rate_percent", e.target.value)}
              />
            </Field>
            <Field label="Loan date">
              <Input
                type="date"
                required
                value={loanForm.loan_date}
                onChange={(e) => updateLoanField("loan_date", e.target.value)}
              />
            </Field>
            <Field label="Due date">
              <Input
                type="date"
                required
                value={loanForm.due_date}
                onChange={(e) => updateLoanField("due_date", e.target.value)}
              />
            </Field>
            <Field label="Installment type">
              <Select
                value={loanForm.installment_type}
                onChange={(e) => updateLoanField("installment_type", e.target.value)}
              >
                <option value="daily">Daily</option>
                <option value="weekly">Weekly</option>
                <option value="monthly">Monthly</option>
                <option value="quarterly">Quarterly</option>
                <option value="one_time">One time</option>
              </Select>
            </Field>
            <Field label="Security / collateral">
              <Input
                value={loanForm.security}
                onChange={(e) => updateLoanField("security", e.target.value)}
              />
            </Field>
          </div>
          <Field label="Purpose">
            <Input
              value={loanForm.purpose}
              onChange={(e) => updateLoanField("purpose", e.target.value)}
            />
          </Field>

          {loanError && (
            <p className="text-sm text-[var(--brick)] bg-[var(--brick-soft)] rounded-md px-3 py-2">
              {loanError}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="ghost" onClick={() => setLoanModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={createLoanMutation.isPending}>
              {createLoanMutation.isPending ? "Creating…" : "Create loan"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
