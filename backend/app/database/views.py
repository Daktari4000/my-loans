"""Dashboard projections over the shared lending records."""

from datetime import date, datetime, timedelta, timezone
import json

from app.database.repositories import major


def amount(value):
    return float(major(value or 0))


class LendingViews:
    def __init__(self, store):
        self.store = store

    def borrower_profile(self, borrower_id):
        row = self.store.one(
            "SELECT id, account_reference, display_name, created_at FROM public.borrower_profiles WHERE id = %s",
            (borrower_id,),
        )
        return dict(id=str(row[0]), account_reference=row[1], full_name=row[2], created_at=str(row[3]))

    def applications(self, borrower_id=None):
        sql = (
            "SELECT a.id, a.status, a.submitted_at, q.principal_minor, q.term_months, b.display_name, "
            "a.application_details, a.public_reference "
            "FROM public.loan_applications a JOIN public.application_quotes q ON q.application_id = a.id "
            "JOIN public.borrower_profiles b ON b.id = a.borrower_id "
        )
        values = ()
        if borrower_id is not None:
            sql += "WHERE a.borrower_id = %s "
            values = (borrower_id,)
        rows = self.store.execute(sql + "ORDER BY a.created_at DESC, a.id", values).fetchall()
        return [dict(id=str(r[0]), application_reference=r[7], tracking_reference=r[7], status=r[1],
                     submitted_at=str(r[2]), requested_amount=amount(r[3]), requested_term_months=r[4],
                     full_name=r[5], details=json.loads(r[6]) if isinstance(r[6], str) else r[6]) for r in rows]

    def events(self, borrower_id, application_id):
        rows = self.store.execute(
            "SELECT e.next_status, e.recorded_at, e.previous_status, e.actor_kind FROM public.application_events e "
            "JOIN public.loan_applications a ON a.id = e.application_id "
            "WHERE a.borrower_id = %s AND a.id = %s ORDER BY e.event_number",
            (borrower_id, application_id),
        ).fetchall()
        return [dict(new_status=r[0], event_time=str(r[1]), previous_status=r[2], actor_kind=r[3]) for r in rows]

    def offers(self, borrower_id=None):
        sql = (
            "SELECT o.id, a.id, q.principal_minor, q.interest_minor, q.fee_minor, q.total_repayment_minor, "
            "o.expires_at, o.accepted_at, b.display_name, a.status, a.public_reference FROM public.loan_offers o "
            "JOIN public.application_quotes q ON q.id = o.quote_id "
            "JOIN public.loan_applications a ON a.id = q.application_id "
            "JOIN public.borrower_profiles b ON b.id = a.borrower_id "
        )
        values = ()
        if borrower_id is not None:
            sql += "WHERE a.borrower_id = %s "
            values = (borrower_id,)
        rows = self.store.execute(sql + "ORDER BY o.offered_at DESC, o.id", values).fetchall()
        return [dict(offer_id=str(r[0]), id=str(r[0]), application_id=str(r[1]),
                     application_reference=r[10], tracking_reference=r[10], principal=amount(r[2]),
                     interest_amount=amount(r[3]), fee_amount=amount(r[4]), total_repayment=amount(r[5]),
                     expires_at=str(r[6]) if r[6] else None, offer_status="ACCEPTED" if r[7] else "PENDING",
                     full_name=r[8], application_status=r[9]) for r in rows]

    def loans(self, borrower_id=None):
        sql = (
            "SELECT l.id, l.status, q.principal_minor, b.display_name, "
            "COALESCE((SELECT SUM(i.principal_minor) FROM public.repayment_instalments i WHERE i.loan_id = l.id),0), "
            "COALESCE((SELECT SUM(i.interest_minor) FROM public.repayment_instalments i WHERE i.loan_id = l.id),0), "
            "COALESCE((SELECT SUM(x.principal_minor) FROM public.repayment_allocations x "
            "JOIN public.repayment_instalments i ON i.id = x.instalment_id WHERE i.loan_id = l.id),0), "
            "COALESCE((SELECT SUM(x.interest_minor) FROM public.repayment_allocations x "
            "JOIN public.repayment_instalments i ON i.id = x.instalment_id WHERE i.loan_id = l.id),0), "
            "(SELECT MAX(i.due_date) FROM public.repayment_instalments i WHERE i.loan_id = l.id) "
            "FROM public.loans l JOIN public.loan_offers o ON o.id = l.offer_id "
            "JOIN public.application_quotes q ON q.id = o.quote_id "
            "JOIN public.loan_applications a ON a.id = q.application_id "
            "JOIN public.borrower_profiles b ON b.id = a.borrower_id "
        )
        values = ()
        if borrower_id is not None:
            sql += "WHERE a.borrower_id = %s "
            values = (borrower_id,)
        rows = self.store.execute(sql + "ORDER BY l.created_at DESC, l.id", values).fetchall()
        return [dict(id=str(r[0]), loan_reference=str(r[0]), status=r[1], principal=amount(r[2]), full_name=r[3],
                     outstanding_principal=amount(r[4]-r[6]), outstanding_interest=amount(r[5]-r[7]),
                     maturity_date=str(r[8]) if r[8] else None) for r in rows]

    def schedule(self, borrower_id, loan_id):
        rows = self.store.execute(
            "SELECT i.id, i.due_date, i.principal_minor, i.interest_minor, "
            "COALESCE((SELECT SUM(x.principal_minor + x.interest_minor) FROM public.repayment_allocations x "
            "WHERE x.instalment_id = i.id),0) FROM public.repayment_instalments i "
            "JOIN public.loans l ON l.id = i.loan_id JOIN public.loan_offers o ON o.id = l.offer_id "
            "JOIN public.application_quotes q ON q.id = o.quote_id "
            "JOIN public.loan_applications a ON a.id = q.application_id "
            "WHERE a.borrower_id = %s AND l.id = %s ORDER BY i.instalment_number", (borrower_id, loan_id),
        ).fetchall()
        return [dict(id=str(r[0]), due_date=str(r[1]), amount_due=amount(r[2]+r[3]), amount_paid=amount(r[4]),
                     status="PAID" if r[4] == r[2]+r[3] else "PENDING") for r in rows]

    def borrower_overview(self, borrower_id):
        applications = self.applications(borrower_id)
        loans = self.loans(borrower_id)
        pending = [s for loan in loans if loan["status"] == "ACTIVE"
                   for s in self.schedule(borrower_id, loan["id"]) if s["amount_due"] > s["amount_paid"]]
        pending.sort(key=lambda s: s["due_date"])
        next_repayment = None
        if pending:
            next_repayment = dict(pending[0], remaining=pending[0]["amount_due"]-pending[0]["amount_paid"])
        return dict(loans=loans, latest_application=applications[0] if applications else None,
                    next_repayment=next_repayment)

    def payments(self, borrower_id=None):
        sql = (
            "SELECT p.id, p.purpose, p.amount_minor, p.external_reference, p.recorded_at, p.payment_status, "
            "p.provider, p.provider_request_id, p.provider_transaction_id, p.confirmed_at, a.public_reference "
            "FROM public.payment_records p JOIN public.loan_applications a ON a.id = p.application_id "
        )
        values = ()
        if borrower_id is not None:
            sql += "WHERE a.borrower_id = %s "
            values = (borrower_id,)
        rows = self.store.execute(sql + "ORDER BY p.recorded_at DESC, p.id", values).fetchall()
        return [dict(id=str(r[0]), request_type=r[1], payment_type=r[1], amount=amount(r[2]),
                     external_reference=r[3], provider_transaction_reference=r[8] or r[3],
                     provider=r[6], provider_request_id=r[7], application_reference=r[10],
                     created_at=str(r[4]), confirmed_at=str(r[9]) if r[9] else None,
                     status=str(r[5]).upper()) for r in rows]

    def support(self, borrower_id):
        rows = self.store.execute(
            "SELECT id, subject, status, created_at FROM public.support_tickets WHERE borrower_id = %s "
            "ORDER BY created_at DESC, id", (borrower_id,),
        ).fetchall()
        return [dict(id=str(r[0]), subject=r[1], status=r[2], created_at=str(r[3])) for r in rows]

    def admin_overview(self):
        count, = self.store.one("SELECT COUNT(*) FROM public.borrower_profiles")
        apps = self.applications()
        loans = self.loans()
        repayments = self.repayments()
        support = self.admin_support()
        kenya = timezone(timedelta(hours=3))
        today = datetime.now(kenya).date()

        def local_day(value):
            moment = value if isinstance(value, datetime) else datetime.fromisoformat(str(value))
            if moment.tzinfo is None:
                moment = moment.replace(tzinfo=timezone.utc)
            return moment.astimezone(kenya).date()

        disbursements = self.store.execute(
            "SELECT amount_minor, recorded_at FROM public.disbursement_records"
        ).fetchall()
        payments = self.store.execute(
            "SELECT amount_minor, recorded_at FROM public.payment_records WHERE purpose = 'REPAYMENT'"
        ).fetchall()
        overdue = [r for r in repayments if date.fromisoformat(r["due_date"]) < today
                   and r["amount_due"] > r["amount_paid"]]
        pending = sum(a["status"] in ("SUBMITTED", "UNDER_REVIEW") for a in apps)
        events = self.store.execute(
            "SELECT application_id, next_status, recorded_at FROM public.application_events "
            "ORDER BY recorded_at DESC, event_number DESC LIMIT 10"
        ).fetchall()
        return dict(total_borrowers=count, pending_applications=pending,
                    active_loans=sum(l["status"] == "ACTIVE" for l in loans),
                    outstanding_portfolio=sum(l["outstanding_principal"] + l["outstanding_interest"] for l in loans),
                    disbursed_today=amount(sum(r[0] for r in disbursements if local_day(r[1]) == today)),
                    repayments_today=amount(sum(r[0] for r in payments if local_day(r[1]) == today)),
                    overdue_amount=round(sum(r["amount_due"] - r["amount_paid"] for r in overdue), 2),
                    queues=[dict(label="Applications requiring review", count=pending),
                            dict(label="Overdue repayments", count=len(overdue)),
                            dict(label="Unresolved support tickets", count=sum(t["status"] != "CLOSED" for t in support))],
                    recent_activity=[dict(action_type=r[1], resource_reference=str(r[0])) for r in events])

    def borrowers(self):
        rows = self.store.execute(
            "SELECT id, account_reference, display_name, account_status, email, created_at FROM public.borrower_profiles "
            "ORDER BY created_at DESC, id"
        ).fetchall()
        return [dict(id=str(r[0]), account_reference=r[1], full_name=r[2], account_status=r[3],
                     email=r[4], created_at=str(r[5])) for r in rows]

    def staff(self):
        rows = self.store.execute(
            "SELECT id, email, role, status, created_at, updated_at FROM public.staff_members "
            "ORDER BY created_at DESC, id"
        ).fetchall()
        return [dict(id=str(r[0]), staff_reference=str(r[0]), email=r[1], admin_role=r[2],
                     role=r[2], status=r[3], is_active=r[3] == 'active',
                     created_at=str(r[4]), updated_at=str(r[5])) for r in rows]

    def audit(self):
        rows = self.store.execute(
            "SELECT id, actor_user_id, event_type, outcome, metadata, created_at "
            "FROM public.security_audit_events ORDER BY created_at DESC, id DESC LIMIT 500"
        ).fetchall()
        return [dict(id=str(r[0]), actor=str(r[1]) if r[1] else 'system', action=r[2],
                     outcome=r[3], details=r[4], created_at=str(r[5])) for r in rows]

    def repayments(self):
        rows = self.store.execute(
            "SELECT i.id, i.loan_id, i.due_date, i.principal_minor, i.interest_minor, b.display_name, "
            "COALESCE((SELECT SUM(x.principal_minor + x.interest_minor) FROM public.repayment_allocations x "
            "WHERE x.instalment_id = i.id),0) FROM public.repayment_instalments i "
            "JOIN public.loans l ON l.id = i.loan_id JOIN public.loan_offers o ON o.id = l.offer_id "
            "JOIN public.application_quotes q ON q.id = o.quote_id JOIN public.loan_applications a ON a.id = q.application_id "
            "JOIN public.borrower_profiles b ON b.id = a.borrower_id ORDER BY i.due_date, i.id"
        ).fetchall()
        return [dict(id=str(r[0]), loan_reference=str(r[1]), due_date=str(r[2]), full_name=r[5],
                     amount_due=amount(r[3]+r[4]), amount_paid=amount(r[6]),
                     status="PAID" if r[6] == r[3]+r[4] else "PENDING") for r in rows]

    def ledger(self):
        rows = self.store.execute(
            "SELECT e.id, j.reference, e.account_code, e.debit_minor, e.credit_minor, j.recorded_at "
            "FROM public.ledger_entries e JOIN public.ledger_journals j ON j.id = e.journal_id "
            "ORDER BY j.recorded_at DESC, j.id, e.id"
        ).fetchall()
        return [dict(id=str(r[0]), transaction_reference=r[1], ledger_account_reference=r[2],
                     debit_amount=amount(r[3]), credit_amount=amount(r[4]), posted_at=str(r[5])) for r in rows]

    def admin_support(self):
        rows = self.store.execute(
            "SELECT t.id, b.display_name, t.subject, t.status, t.created_at FROM public.support_tickets t "
            "JOIN public.borrower_profiles b ON b.id = t.borrower_id ORDER BY t.created_at DESC, t.id"
        ).fetchall()
        return [dict(id=str(r[0]), full_name=r[1], subject=r[2], status=r[3], created_at=str(r[4])) for r in rows]

    def notifications(self, borrower_id=None):
        sql = (
            "SELECT n.id, n.event_type, n.created_at, b.display_name FROM public.notifications n "
            "JOIN public.loan_applications a ON a.id = n.application_id "
            "JOIN public.borrower_profiles b ON b.id = a.borrower_id "
        )
        values = ()
        if borrower_id is not None:
            sql += "WHERE a.borrower_id = %s "
            values = (borrower_id,)
        rows = self.store.execute(sql + "ORDER BY n.created_at DESC, n.id", values).fetchall()
        return [dict(id=str(r[0]), notification_type=r[1], created_at=str(r[2]), full_name=r[3],
                     delivery_status="RECORDED") for r in rows]

    def pricing(self):
        rows = self.store.execute(
            "SELECT v.version_code, v.status, "
            "COALESCE(p.min_principal_minor, MIN(r.principal_minor)), "
            "COALESCE(p.max_principal_minor, MAX(r.principal_minor)), COUNT(r.principal_minor), "
            "p.withdrawal_fee_mode, p.withdrawal_fee_rate_ppm "
            "FROM public.loan_pricing_versions v "
            "JOIN public.pricing_rules r ON r.version_code = v.version_code "
            "LEFT JOIN public.pricing_amount_policies p ON p.version_code = v.version_code "
            "AND p.product_code = 'ALL_SUPPORTED_PRODUCTS' "
            "GROUP BY v.version_code, v.status, p.min_principal_minor, p.max_principal_minor, "
            "p.withdrawal_fee_mode, p.withdrawal_fee_rate_ppm ORDER BY v.version_code"
        ).fetchall()
        return [dict(name=r[0], version_code=r[0], status=r[1], minimum_amount=amount(r[2]),
                     maximum_amount=amount(r[3]), pricing_rule_count=r[4],
                     withdrawal_fee_mode=r[5], withdrawal_fee_rate_ppm=r[6]) for r in rows]

    def statement(self, borrower_id, loan_id):
        loan = next((item for item in self.loans(borrower_id) if item["id"] == str(loan_id)), None)
        if loan is None:
            raise ValueError("Loan not found")
        return dict(loan=loan, instalments=self.schedule(borrower_id, loan_id))

    def admin_view(self, resource, *, search="", offset=0, limit=50):
        """Build the dashboard response from the same records used by borrowers."""
        if resource == "overview":
            return {"data": self.admin_overview(), "meta": {}}
        readers = {
            "borrowers": self.borrowers, "applications": self.applications,
            "approvals": self.applications, "offers": self.offers, "loans": self.loans,
            "repayments": self.repayments, "payments": self.payments, "ledger": self.ledger,
            "mpesa": self.payments, "products": self.pricing, "support": self.admin_support,
            "notifications": self.notifications, "staff": self.staff, "audit": self.audit,
        }
        if resource in {"risk", "kyc", "reports", "settings"}:
            return {"data": [], "meta": {"implemented": False, "reason": "No live source projection exists for this workspace."}}
        if resource not in readers:
            raise ValueError("This workspace has no implemented data projection")
        if offset < 0 or not 1 <= limit <= 100:
            raise ValueError("Invalid page bounds")
        rows = readers[resource]()
        if resource == "approvals":
            rows = [row for row in rows if row["status"] in {"SUBMITTED", "UNDER_REVIEW"}]
        if search:
            term = search.casefold()
            rows = [row for row in rows if any(term in str(value).casefold() for value in row.values())]
        return {"data": rows[offset:offset+limit], "meta": {"total": len(rows), "offset": offset, "limit": limit}}

    def borrower_view(self, borrower_id, resource):
        """Build borrower projections for an already identified borrower."""
        readers = {
            "overview": self.borrower_overview, "applications": self.applications,
            "offers": self.offers, "payments": self.payments, "profile": self.borrower_profile,
            "support": self.support, "loans": self.loans, "notifications": self.notifications,
        }
        if borrower_id is None or resource not in readers:
            raise ValueError("A borrower and known resource are required")
        return readers[resource](borrower_id)
