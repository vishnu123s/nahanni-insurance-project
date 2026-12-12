from decimal import Decimal
from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from .models import (
    Agent,
    AgentCommission,
    Customer,
    Policy,
    PolicyTransaction,
    ServiceTicket,
)
from .services import process_policy_lifecycle


def dashboard(request):
    policies = Policy.objects.select_related("customer", "agent").order_by("-id")
    transactions = PolicyTransaction.objects.select_related("policy").order_by("-id")[:10]
    commissions = AgentCommission.objects.select_related("agent", "transaction__policy").order_by("-id")[:10]
    tickets = ServiceTicket.objects.select_related("customer", "policy").order_by("-id")

    total_commission = AgentCommission.objects.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    context = {
        "policies": policies,
        "transactions": transactions,
        "commissions": commissions,
        "tickets": tickets,
        "total_policies": policies.count(),
        "active_policies": policies.filter(status=Policy.Status.ACTIVE).count(),
        "auto_count": policies.filter(policy_type=Policy.PolicyType.AUTO).count(),
        "property_count": policies.filter(policy_type=Policy.PolicyType.PROPERTY).count(),
        "open_tickets": tickets.exclude(status=ServiceTicket.TicketStatus.RESOLVED).count(),
        "total_commission": total_commission,
        "customers": Customer.objects.all(),
        "agents": Agent.objects.all(),
    }
    return render(request, "insurance/dashboard.html", context)


def create_policy_view(request):
    if request.method == "POST":
        policy_number = request.POST.get("policy_number", "").strip()
        customer_id = request.POST.get("customer")
        agent_id = request.POST.get("agent") or None
        policy_type = request.POST.get("policy_type")
        premium = Decimal(request.POST.get("premium", "0"))
        vehicle_vin = request.POST.get("vehicle_vin", "").strip() or None
        vehicle_model = request.POST.get("vehicle_model", "").strip() or None
        property_address = request.POST.get("property_address", "").strip() or None
        property_value_raw = request.POST.get("property_value", "").strip()
        property_value = Decimal(property_value_raw) if property_value_raw else None

        customer = get_object_or_404(Customer, pk=customer_id)
        agent = Agent.objects.filter(pk=agent_id).first() if agent_id else None

        try:
            policy = Policy.objects.create(
                policy_number=policy_number,
                customer=customer,
                agent=agent,
                policy_type=policy_type,
                premium=premium,
                vehicle_vin=vehicle_vin,
                vehicle_model=vehicle_model,
                property_address=property_address,
                property_value=property_value,
            )
            process_policy_lifecycle(
                policy=policy,
                txn_type=PolicyTransaction.TransactionType.NEW_BUSINESS,
                notes="New Business issued via Dashboard.",
            )
            messages.success(request, f"Policy {policy.policy_number} created and commission calculated!")
        except IntegrityError:
            messages.error(
                request,
                f"Policy number '{policy_number}' already exists. Please use a unique policy number.",
            )

        return redirect("dashboard")

    return redirect("dashboard")


def policy_action_view(request, policy_id, action):
    policy = get_object_or_404(Policy, pk=policy_id)

    action_map = {
        "terminate": PolicyTransaction.TransactionType.TERMINATION,
        "reinstate": PolicyTransaction.TransactionType.REINSTATEMENT,
        "renew": PolicyTransaction.TransactionType.RENEWAL,
    }

    txn_type = action_map.get(action)
    if not txn_type:
        messages.error(request, "Invalid policy action.")
        return redirect("dashboard")

    try:
        process_policy_lifecycle(policy=policy, txn_type=txn_type)
        messages.success(request, f"{action.title()} completed for policy {policy.policy_number}.")
    except ValueError as exc:
        messages.error(request, str(exc))

    return redirect("dashboard")


def endorsement_view(request, policy_id):
    policy = get_object_or_404(Policy, pk=policy_id)

    if request.method == "POST":
        new_premium = Decimal(request.POST.get("new_premium", str(policy.premium)))
        notes = request.POST.get("notes", "").strip() or "Mid-term policy endorsement."
        try:
            process_policy_lifecycle(
                policy=policy,
                txn_type=PolicyTransaction.TransactionType.ENDORSEMENT,
                new_premium=new_premium,
                notes=notes,
            )
            messages.success(request, f"Endorsement updated for {policy.policy_number}.")
            return redirect("dashboard")
        except ValueError as exc:
            messages.error(request, str(exc))

    return render(request, "insurance/endorsement.html", {"policy": policy})


def create_ticket_view(request):
    if request.method == "POST":
        customer = get_object_or_404(Customer, pk=request.POST.get("customer"))
        policy_id = request.POST.get("policy") or None
        policy = Policy.objects.filter(pk=policy_id).first() if policy_id else None
        subject = request.POST.get("subject", "").strip()
        description = request.POST.get("description", "").strip()

        ServiceTicket.objects.create(
            customer=customer,
            policy=policy,
            subject=subject,
            description=description,
        )
        messages.success(request, "CSM Service Ticket created.")
    return redirect("dashboard")


def resolve_ticket_view(request, ticket_id):
    ticket = get_object_or_404(ServiceTicket, pk=ticket_id)
    ticket.status = ServiceTicket.TicketStatus.RESOLVED
    ticket.save()
    messages.success(request, f"Ticket #{ticket.id} marked as Resolved.")
    return redirect("dashboard")