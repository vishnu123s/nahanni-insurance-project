from django.db import models
from django.utils import timezone


class Customer(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    mobile = models.CharField(max_length=15)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.email})"


class Agent(models.Model):
    agent_code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    agency_name = models.CharField(max_length=120)
    new_business_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.00)  # %
    renewal_rate = models.DecimalField(max_digits=5, decimal_places=2, default=5.00)        # %

    def __str__(self):
        return f"{self.agent_code} - {self.name} ({self.agency_name})"


class Policy(models.Model):
    class PolicyType(models.TextChoices):
        AUTO = "AUTO", "Auto Insurance"
        PROPERTY = "PROPERTY", "Property Insurance"

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        TERMINATED = "TERMINATED", "Terminated"
        REINSTATED = "REINSTATED", "Reinstated"
        EXPIRED = "EXPIRED", "Expired"

    policy_number = models.CharField(max_length=30, unique=True)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="policies")
    agent = models.ForeignKey(
        Agent,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="policies",
    )
    policy_type = models.CharField(max_length=20, choices=PolicyType.choices)
    premium = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)

    # Auto-specific optional details
    vehicle_vin = models.CharField(max_length=50, blank=True, null=True)
    vehicle_model = models.CharField(max_length=100, blank=True, null=True)

    # Property-specific optional details
    property_address = models.TextField(blank=True, null=True)
    property_value = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)

    start_date = models.DateField(default=timezone.now)
    end_date = models.DateField(blank=True, null=True)
    created_date = models.DateField(auto_now_add=True)

    def __str__(self):
        return f"{self.policy_number} - {self.get_policy_type_display()} ({self.status})"


class PolicyTransaction(models.Model):
    class TransactionType(models.TextChoices):
        NEW_BUSINESS = "NEW_BUSINESS", "New Business"
        ENDORSEMENT = "ENDORSEMENT", "Endorsement"
        TERMINATION = "TERMINATION", "Termination"
        REINSTATEMENT = "REINSTATEMENT", "Reinstatement"
        RENEWAL = "RENEWAL", "Renewal"

    policy = models.ForeignKey(Policy, on_delete=models.CASCADE, related_name="transactions")
    transaction_type = models.CharField(max_length=20, choices=TransactionType.choices)
    premium_delta = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.policy.policy_number} | {self.get_transaction_type_display()}"


class AgentCommission(models.Model):
    agent = models.ForeignKey(Agent, on_delete=models.CASCADE, related_name="commissions")
    transaction = models.OneToOneField(
        PolicyTransaction,
        on_delete=models.CASCADE,
        related_name="commission",
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_paid = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.agent.agent_code}: ${self.amount}"


class ServiceTicket(models.Model):
    """CSM (Customer Service Management) request tracking."""

    class TicketStatus(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"

    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="tickets")
    policy = models.ForeignKey(
        Policy,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tickets",
    )
    subject = models.CharField(max_length=150)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=TicketStatus.choices, default=TicketStatus.OPEN)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"#{self.id} - {self.subject} [{self.status}]"