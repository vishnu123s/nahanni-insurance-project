from django.test import TestCase

# Create your tests here.
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from .models import (
    Agent,
    AgentCommission,
    Customer,
    Policy,
    PolicyTransaction,
    ServiceTicket,
)
from .services import process_policy_lifecycle


class NahanniInsuranceTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(
            name="Raju",
            email="raju@example.com",
            mobile="9876543210",
            address="SR Nagar, Hyderabad",
        )
        self.agent = Agent.objects.create(
            agent_code="AGT101",
            name="Kiran",
            agency_name="Allstate Metro Agency",
            new_business_rate=Decimal("10.00"),
            renewal_rate=Decimal("5.00"),
        )
        self.policy = Policy.objects.create(
            policy_number="POL-AUTO-001",
            customer=self.customer,
            agent=self.agent,
            policy_type=Policy.PolicyType.AUTO,
            premium=Decimal("1000.00"),
            vehicle_vin="VIN999888777",
            vehicle_model="Hyundai i20",
        )

    def test_new_business_creates_transaction_and_commission(self):
        txn = process_policy_lifecycle(
            policy=self.policy,
            txn_type=PolicyTransaction.TransactionType.NEW_BUSINESS,
        )
        self.assertEqual(self.policy.status, Policy.Status.ACTIVE)
        self.assertEqual(txn.premium_delta, Decimal("1000.00"))

        commission = AgentCommission.objects.get(transaction=txn)
        self.assertEqual(commission.amount, Decimal("100.00"))  # 10% of 1000

    def test_endorsement_updates_premium_and_delta(self):
        txn = process_policy_lifecycle(
            policy=self.policy,
            txn_type=PolicyTransaction.TransactionType.ENDORSEMENT,
            new_premium=Decimal("1250.00"),
            notes="Added additional driver",
        )
        self.policy.refresh_from_db()
        self.assertEqual(self.policy.premium, Decimal("1250.00"))
        self.assertEqual(txn.premium_delta, Decimal("250.00"))

    def test_termination_and_reinstatement_flow(self):
        process_policy_lifecycle(
            policy=self.policy,
            txn_type=PolicyTransaction.TransactionType.TERMINATION,
        )
        self.policy.refresh_from_db()
        self.assertEqual(self.policy.status, Policy.Status.TERMINATED)

        process_policy_lifecycle(
            policy=self.policy,
            txn_type=PolicyTransaction.TransactionType.REINSTATEMENT,
        )
        self.policy.refresh_from_db()
        self.assertEqual(self.policy.status, Policy.Status.REINSTATED)

    def test_cannot_reinstate_active_policy(self):
        with self.assertRaises(ValueError):
            process_policy_lifecycle(
                policy=self.policy,
                txn_type=PolicyTransaction.TransactionType.REINSTATEMENT,
            )

    def test_renewal_calculates_renewal_commission(self):
        txn = process_policy_lifecycle(
            policy=self.policy,
            txn_type=PolicyTransaction.TransactionType.RENEWAL,
        )
        self.assertEqual(self.policy.status, Policy.Status.ACTIVE)
        commission = AgentCommission.objects.get(transaction=txn)
        self.assertEqual(commission.amount, Decimal("50.00"))  # 5% of 1000

    def test_dashboard_loads_and_ticket_can_be_created(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)

        ticket = ServiceTicket.objects.create(
            customer=self.customer,
            policy=self.policy,
            subject="Address Change",
            description="Update billing address",
        )
        self.assertEqual(ticket.status, ServiceTicket.TicketStatus.OPEN)