from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    # Core Role Flags
    is_provider = models.BooleanField(default=False)
    is_seeker = models.BooleanField(default=True)
    is_operator = models.BooleanField(default=False)
    is_partner = models.BooleanField(default=False)
    
    # Account Type for registration tracking
    ACCOUNT_TYPE_CHOICES = [
        ('seeker', 'Buy/Rent Machine'),
        ('provider', 'Sell/Rent Machine'),
        ('operator', 'Machine Operator'),
        ('partner', 'Business Partner'),
        ('operator_provider', 'Operator + Owner'),
    ]
    account_type = models.CharField(
        max_length=30, 
        choices=ACCOUNT_TYPE_CHOICES, 
        default='seeker'
    )
    
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    company_name = models.CharField(max_length=255, blank=True, null=True)

    def save(self, *args, **kwargs):
        # Sync booleans with account_type
        # Default: all accounts can seek (is_seeker = True)
        self.is_seeker = True
        
        if self.account_type == 'provider':
            self.is_provider = True
        elif self.account_type == 'operator':
            self.is_operator = True
        elif self.account_type == 'partner':
            self.is_partner = True
        elif self.account_type == 'operator_provider':
            self.is_operator = True
            self.is_provider = True
            
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.account_type})"
