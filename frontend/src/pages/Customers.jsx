import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { Search, Plus } from "lucide-react";
import { customersApi } from "../api/resources";
import { apiErrorMessage } from "../api/client";
import { Button, Input, Field, Textarea } from "../components/Form";
import Modal from "../components/Modal";
import Stamp from "../components/Stamp";
import { CUSTOMER_STATUS_STYLES } from "../lib/format";

const emptyCustomer = {
  name: "",
  phone: "",
  alternate_phone: "",
  father_husband_name: "",
  address: "",
  village: "",
  occupation: "",
  aadhaar: "",
  pan: "",
  notes: "",
};

export default function Customers() {
  const [q, setQ] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [form, setForm] = useState(emptyCustomer);
  const [formError, setFormError] = useState("");
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const { data: customers, isLoading } = useQuery({
    queryKey: ["customers", q],
    queryFn: () => customersApi.list(q).then((r) => r.data),
  });

  const createMutation = useMutation({
    mutationFn: (data) => customersApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["customers"] });
      setModalOpen(false);
      setForm(emptyCustomer);
    },
    onError: (err) => setFormError(apiErrorMessage(err, "Could not save customer.")),
  });

  function handleSubmit(e) {
    e.preventDefault();
    setFormError("");
    createMutation.mutate(form);
  }

  function updateField(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
  }

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="font-display text-3xl text-[var(--ink)]">Customers</h1>
          <p className="text-sm text-[var(--ink-soft)] mt-1">
            {customers?.length ?? 0} customer{customers?.length === 1 ? "" : "s"} on record
          </p>
        </div>
        <Button onClick={() => setModalOpen(true)}>
          <Plus size={16} /> Add customer
        </Button>
      </div>

      <div className="relative mb-5 max-w-sm">
        <Search
          size={16}
          className="absolute left-3 top-1/2 -translate-y-1/2 text-[var(--ink-soft)]"
        />
        <Input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search name, phone, aadhaar, village…"
          className="pl-9"
        />
      </div>

      <div className="bg-[var(--paper-raised)] border border-[var(--paper-line)] rounded-md overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-[var(--paper-line)] text-left text-xs uppercase tracking-wide text-[var(--ink-soft)]">
              <th className="px-5 py-3 font-medium">Code</th>
              <th className="px-5 py-3 font-medium">Name</th>
              <th className="px-5 py-3 font-medium">Phone</th>
              <th className="px-5 py-3 font-medium">Village</th>
              <th className="px-5 py-3 font-medium">Status</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr>
                <td colSpan={5} className="px-5 py-6 text-center text-[var(--ink-soft)]">
                  Loading…
                </td>
              </tr>
            )}
            {!isLoading && customers?.length === 0 && (
              <tr>
                <td colSpan={5} className="px-5 py-8 text-center text-[var(--ink-soft)]">
                  No customers yet. Add the first one to start the ledger.
                </td>
              </tr>
            )}
            {customers?.map((c) => (
              <tr
                key={c.id}
                onClick={() => navigate(`/customers/${c.id}`)}
                className="border-b border-[var(--paper-line)] last:border-0 hover:bg-[var(--ledger-green-dim)]/40 cursor-pointer transition-colors"
              >
                <td className="px-5 py-3 font-figures text-[var(--ink-soft)]">{c.customer_code}</td>
                <td className="px-5 py-3 font-medium text-[var(--ink)]">{c.name}</td>
                <td className="px-5 py-3 font-figures">{c.phone || "—"}</td>
                <td className="px-5 py-3">{c.village || "—"}</td>
                <td className="px-5 py-3">
                  <Stamp label={c.status} styles={CUSTOMER_STATUS_STYLES[c.status]} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title="Add customer">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Field label="Full name">
              <Input
                required
                value={form.name}
                onChange={(e) => updateField("name", e.target.value)}
              />
            </Field>
            <Field label="Phone">
              <Input
                value={form.phone}
                onChange={(e) => updateField("phone", e.target.value)}
              />
            </Field>
            <Field label="Alternate phone">
              <Input
                value={form.alternate_phone}
                onChange={(e) => updateField("alternate_phone", e.target.value)}
              />
            </Field>
            <Field label="Father / Husband name">
              <Input
                value={form.father_husband_name}
                onChange={(e) => updateField("father_husband_name", e.target.value)}
              />
            </Field>
            <Field label="Village">
              <Input
                value={form.village}
                onChange={(e) => updateField("village", e.target.value)}
              />
            </Field>
            <Field label="Occupation">
              <Input
                value={form.occupation}
                onChange={(e) => updateField("occupation", e.target.value)}
              />
            </Field>
            <Field label="Aadhaar">
              <Input
                value={form.aadhaar}
                onChange={(e) => updateField("aadhaar", e.target.value)}
              />
            </Field>
            <Field label="PAN">
              <Input value={form.pan} onChange={(e) => updateField("pan", e.target.value)} />
            </Field>
          </div>
          <Field label="Address">
            <Textarea
              rows={2}
              value={form.address}
              onChange={(e) => updateField("address", e.target.value)}
            />
          </Field>
          <Field label="Notes">
            <Textarea
              rows={2}
              value={form.notes}
              onChange={(e) => updateField("notes", e.target.value)}
            />
          </Field>

          {formError && (
            <p className="text-sm text-[var(--brick)] bg-[var(--brick-soft)] rounded-md px-3 py-2">
              {formError}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="ghost" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={createMutation.isPending}>
              {createMutation.isPending ? "Saving…" : "Save customer"}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
