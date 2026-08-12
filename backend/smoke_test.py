"""
Quick end-to-end smoke test: bootstrap admin -> login -> create customer ->
create a loan (monthly interest) -> receive two payments -> check balance
-> check dashboard -> check audit log. Run with:
    python3 smoke_test.py
"""
import os
import sys

# Fresh DB for a clean run
db_path = os.path.join(os.path.dirname(__file__), "..", "database", "finance.db")
if os.path.exists(db_path):
    os.remove(db_path)

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def check(label, resp, expect=200):
    ok = resp.status_code == expect
    print(f"[{'OK' if ok else 'FAIL'}] {label} -> {resp.status_code}")
    if not ok:
        print("   ", resp.text)
        sys.exit(1)
    return resp.json()


# 1. Bootstrap admin
data = check("bootstrap admin", client.post("/api/auth/bootstrap", json={
    "username": "dad", "password": "secret123", "full_name": "Manjunath", "role": "admin"
}), 200)

# 2. Login
token_data = check("login", client.post("/api/auth/login", json={
    "username": "dad", "password": "secret123"
}))
token = token_data["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 3. Create a customer
customer = check("create customer", client.post("/api/customers", json={
    "name": "Ramesh Kumar",
    "phone": "9876543210",
    "village": "Anantapur",
    "aadhaar": "1234-5678-9012",
}, headers=headers), 201)
print("   customer_code:", customer["customer_code"])

# 4. Create a loan: 10,000 principal, 2% per month, monthly installment, 6 month term
loan = check("create loan", client.post("/api/loans", json={
    "customer_id": customer["id"],
    "principal": 10000,
    "interest_type": "monthly",
    "interest_rate": 2.0,   # 2% per month
    "loan_date": "2026-02-08",
    "due_date": "2026-08-08",
    "installment_type": "monthly",
    "purpose": "Shop expansion",
    "penalty_rate_percent": 2.0,
}, headers=headers), 201)
print("   loan_number:", loan["loan_number"])

# 5. Check balance before any payment (loan_date 6 months before "today" 2026-08-08)
balance = check("get balance (pre-payment)", client.get(f"/api/loans/{loan['id']}/balance", headers=headers))
print("   balance:", balance)

# 6. Receive a payment
payment1 = check("receive payment #1", client.post("/api/payments", json={
    "loan_id": loan["id"],
    "amount": 5000,
    "payment_date": "2026-08-01",
    "payment_mode": "cash",
    "collector": "Manjunath",
}, headers=headers), 201)
print("   receipt_number:", payment1["receipt_number"], "| principal_c:", payment1["principal_component"],
      "interest_c:", payment1["interest_component"], "penalty_c:", payment1["penalty_component"])

# 7. Check balance after payment
balance2 = check("get balance (post-payment)", client.get(f"/api/loans/{loan['id']}/balance", headers=headers))
print("   balance after payment:", balance2)

# 8. Payment history
history = check("payment history", client.get(f"/api/payments/loan/{loan['id']}", headers=headers))
print("   payments recorded:", len(history))

# 9. Reverse the payment
reversed_payment = check("reverse payment", client.post(
    f"/api/payments/{payment1['id']}/reverse", json={"reason": "Entered by mistake"}, headers=headers))
print("   is_reversed:", reversed_payment["is_reversed"])

# 10. Balance should be back to pre-payment state
balance3 = check("get balance (post-reversal)", client.get(f"/api/loans/{loan['id']}/balance", headers=headers))
assert abs(balance3["outstanding_total"] - balance["outstanding_total"]) < 0.01, "Reversal did not restore balance!"
print("   balance restored correctly after reversal")

# 11. Dashboard summary
dash = check("dashboard summary", client.get("/api/dashboard/summary", headers=headers))
print("   dashboard:", dash)

# 12. Audit log / events
events = check("audit log", client.get("/api/events", headers=headers))
print(f"   {len(events)} events recorded:")
for e in events:
    print(f"     - {e['action']} on {e['entity_type']} by {e['username']} at {e['timestamp']}")

# 13. Search
search = check("search customers", client.get("/api/customers?q=Ramesh", headers=headers))
assert len(search) == 1
print("   search found:", search[0]["name"])

print("\nALL CHECKS PASSED")
