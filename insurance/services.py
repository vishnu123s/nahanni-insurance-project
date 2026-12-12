from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import Policy, PolicyTransaction, AgentCommission


@transaction.atomic
def process_policy_lifecycle(
    policy: Policy,
    txn_type: str,
    new_premium: Decimal | None = None,
    notes: str = "",
):
    """
    Handles New Business, Endorsement, Termination, Reinstatement, and Renewal,
    and automatically calculates Agent Compensation.
    """
    old_premium = policy.premium
    delta = Decimal("0.00")

    if txn_type == PolicyTransaction.TransactionType.NEW_BUSINESS:
        policy.status = Policy.Status.ACTIVE
        delta = policy.premium

    elif txn_type == PolicyTransaction.TransactionType.ENDORSEMENT:
        if policy.status not in {Policy.Status.ACTIVE, Policy.Status.REINSTATED}:
            raise ValueError("Endorsement can only be done on Active or Reinstated policies.")
        if new_premium is None:
            raise ValueError("New premium is required for an Endorsement.")
        delta = new_premium - old_premium
        policy.premium = new_premium

    elif txn_type == PolicyTransaction.TransactionType.TERMINATION:
        if policy.status == Policy.Status.TERMINATED:
            raise ValueError("Policy is already terminated.")
        policy.status = Policy.Status.TERMINATED

    elif txn_type == PolicyTransaction.TransactionType.REINSTATEMENT:
        if policy.status != Policy.Status.TERMINATED:
            raise ValueError("Only terminated policies can be reinstated.")
        policy.status = Policy.Status.REINSTATED

    elif txn_type == PolicyTransaction.TransactionType.RENEWAL:
        if new_premium is not None:
            delta = new_premium - old_premium
            policy.premium = new_premium
        policy.status = Policy.Status.ACTIVE
        base_end = policy.end_date or timezone.now().date()
        policy.end_date = base_end.replace(year=base_end.year + 1)

    else:
        raise ValueError(f"Unsupported transaction type: {txn_type}")

    policy.save()

    # 1. Record Transaction History
    txn = PolicyTransaction.objects.create(
        policy=policy,
        transaction_type=txn_type,
        premium_delta=delta,
        notes=notes or f"{txn_type} processed on {timezone.now().date()}",
    )

    # 2. Calculate Agent Commission (New Business = 10%, Renewal = 5%)
    if policy.agent and txn_type in {
        PolicyTransaction.TransactionType.NEW_BUSINESS,
        PolicyTransaction.TransactionType.RENEWAL,
    }:
        rate = (
            policy.agent.new_business_rate
            if txn_type == PolicyTransaction.TransactionType.NEW_BUSINESS
            else policy.agent.renewal_rate
        )
        commission_amount = (policy.premium * rate) / Decimal("100")
        AgentCommission.objects.create(
            agent=policy.agent,
            transaction=txn,
            amount=commission_amount.quantize(Decimal("0.01")),
        )

    return txn