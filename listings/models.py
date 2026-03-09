from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.utils import timezone
import uuid


# ─────────────────────────────────────────────
 # SOFT DELETE SYSTEM (Mistake #24)
# ─────────────────────────────────────────────

class SoftDeleteQuerySet(models.QuerySet):
    def delete(self):
        return super().update(is_deleted=True, deleted_at=timezone.now())

    def hard_delete(self):
        return super().delete()

    def alive(self):
        return self.filter(is_deleted=False)

    def dead(self):
        return self.filter(is_deleted=True)


class SoftDeleteManager(models.Manager):
    def __init__(self, *args, **kwargs):
        self.alive_only = kwargs.pop('alive_only', True)
        super().__init__(*args, **kwargs)

    def get_queryset(self):
        if self.alive_only:
            return SoftDeleteQuerySet(self.model).alive()
        return SoftDeleteQuerySet(self.model)

    def hard_delete(self):
        return self.get_queryset().hard_delete()


class SoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False, db_index=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    objects = SoftDeleteManager()
    all_objects = SoftDeleteManager(alive_only=False)

    class Meta:
        abstract = True

    def delete(self, **kwargs):
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save()

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
        self.save()


# ─────────────────────────────────────────────
# CATEGORY & BRAND
# ─────────────────────────────────────────────

class Category(SoftDeleteModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    icon = models.CharField(max_length=100, blank=True, null=True)
    parent = models.ForeignKey(
        'self', on_delete=models.CASCADE,
        null=True, blank=True, related_name='subcategories'
    )
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['order', 'name']

    def __str__(self):
        return f"{self.parent.name} -> {self.name}" if self.parent else self.name


class Brand(SoftDeleteModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    logo = models.ImageField(upload_to='brands/', null=True, blank=True)
    country = models.CharField(max_length=100, blank=True, null=True)
    is_popular = models.BooleanField(default=False)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


# ─────────────────────────────────────────────
# MACHINE LISTING — Full 7-Block Structure
# Blueprint §3.2 — Blocks A through G
# ─────────────────────────────────────────────

class MachineListing(SoftDeleteModel):
    """
    The core listing model — replaces the old 'Machine' model.
    Every field maps to the Master Blueprint §3.2 blocks.
    """

    # ── Choices ──
    LISTING_TYPE_CHOICES = [
        ('new_sale', 'New Sale'),
        ('used_sale', 'Used Sale'),
        ('rental', 'Rental'),
        ('lease', 'Lease'),
    ]

    CONDITION_CHOICES = [
        ('new', 'New'),
        ('excellent', 'Excellent'),
        ('good', 'Good'),
        ('fair', 'Fair'),
        ('needs_repair', 'Needs Repair'),
    ]

    FUEL_TYPE_CHOICES = [
        ('diesel', 'Diesel'),
        ('electric', 'Electric'),
        ('hybrid', 'Hybrid'),
        ('petrol', 'Petrol'),
        ('cng', 'CNG'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('under_review', 'Under Review'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('sold', 'Sold / Rented Out'),
        ('expired', 'Expired'),
    ]

    PROVIDER_TYPE_CHOICES = [
        ('dealer', 'Dealer'),
        ('private_owner', 'Private Owner'),
        ('oem', 'OEM'),
        ('rental_company', 'Rental Company'),
    ]

    # ── BLOCK A: Basic Identity ──
    title = models.CharField(
        max_length=255,
        help_text="Auto-generated from Year + Brand + Model + Machine Type, editable"
    )
    slug = models.SlugField(max_length=300, unique=True, blank=True)
    listing_type = models.CharField(max_length=20, choices=LISTING_TYPE_CHOICES)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        related_name='listings',
        help_text="Machine Type (leaf-level category)"
    )
    brand = models.ForeignKey(
        Brand, on_delete=models.PROTECT,
        related_name='listings'
    )
    model_name = models.CharField(max_length=150, help_text="e.g. '3DX Mark III'")
    year_of_manufacture = models.PositiveIntegerField()

    # ── BLOCK B: Condition & Specs ──
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES)
    working_hours = models.PositiveIntegerField(
        null=True, blank=True,
        help_text="Operating hours for used machines"
    )
    engine_brand = models.CharField(max_length=100, blank=True, default='')
    engine_power_hp = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True,
        help_text="Engine power in HP"
    )
    operating_weight_tons = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    fuel_type = models.CharField(
        max_length=20, choices=FUEL_TYPE_CHOICES,
        blank=True, default=''
    )
    attachments = models.JSONField(
        default=list, blank=True,
        help_text="List of attachments: ['bucket', 'hammer', 'thumb']"
    )
    # Dynamic specs stored as JSON — powered by SpecTemplate concept
    custom_specs = models.JSONField(
        default=dict, blank=True,
        help_text="Category-specific specs: {'digging_depth': 5.2, 'bucket_capacity': 0.8}"
    )

    # ── BLOCK C: Pricing ──
    price = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True,
        help_text="Asking price in INR"
    )
    price_on_request = models.BooleanField(default=False)
    price_negotiable = models.BooleanField(default=False)
    rent_rate_daily = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    rent_rate_weekly = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    rent_rate_monthly = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    security_deposit = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    min_rental_period = models.CharField(
        max_length=50, blank=True, default='',
        help_text="e.g. '1 week', '3 days'"
    )
    emi_available = models.BooleanField(default=False)

    # ── BLOCK D: Location & Availability ──
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True, default='')
    pin_code = models.CharField(max_length=10, blank=True, default='')
    latitude = models.DecimalField(
        max_digits=10, decimal_places=7, null=True, blank=True
    )
    longitude = models.DecimalField(
        max_digits=10, decimal_places=7, null=True, blank=True
    )
    available_from = models.DateField(null=True, blank=True)
    delivery_available = models.BooleanField(default=False)
    delivery_radius_km = models.PositiveIntegerField(null=True, blank=True)
    delivery_charge = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True
    )

    # ── BLOCK E: Media ──
    # (Images handled via ListingImage model below)
    video_url = models.URLField(blank=True, default='', help_text="YouTube or Instagram link")

    # ── BLOCK F: Description ──
    short_description = models.CharField(
        max_length=200, blank=True, default='',
        help_text="Shown on listing cards"
    )
    full_description = models.TextField(
        blank=True, default='',
        help_text="Rich text, max 2000 chars"
    )
    highlights = models.JSONField(
        default=list, blank=True,
        help_text="Up to 5 selling points: ['Low hours', 'Recently serviced']"
    )
    reason_for_sale = models.CharField(
        max_length=300, blank=True, default='',
        help_text="For used sales — builds trust"
    )

    # ── BLOCK G: Provider & Verification ──
    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='machine_listings'
    )
    provider_type = models.CharField(
        max_length=20, choices=PROVIDER_TYPE_CHOICES,
        blank=True, default=''
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='draft'
    )
    is_verified = models.BooleanField(
        default=False, help_text="Admin verified listing"
    )
    is_featured = models.BooleanField(
        default=False, help_text="Paid/promoted listing"
    )

    # ── Metrics ──
    views_count = models.PositiveIntegerField(default=0)
    inquiries_count = models.PositiveIntegerField(default=0)

    # ── Timestamps ──
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        # DB indexes for search performance (Mistake #27)
        indexes = [
            models.Index(fields=['city'], name='idx_listing_city'),
            models.Index(fields=['listing_type'], name='idx_listing_type'),
            models.Index(fields=['condition'], name='idx_listing_condition'),
            models.Index(fields=['status'], name='idx_listing_status'),
            models.Index(fields=['price'], name='idx_listing_price'),
            models.Index(fields=['created_at'], name='idx_listing_created'),
            models.Index(fields=['is_featured', '-created_at'], name='idx_listing_featured'),
            models.Index(fields=['category', 'status'], name='idx_listing_cat_status'),
            models.Index(fields=['brand', 'status'], name='idx_listing_brand_status'),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(f"{self.year_of_manufacture}-{self.brand.name}-{self.model_name}-{self.title[:50]}")
            unique_suffix = uuid.uuid4().hex[:8]
            self.slug = f"{base_slug}-{unique_suffix}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


# ─────────────────────────────────────────────
# LISTING IMAGES
# ─────────────────────────────────────────────

class ListingImage(models.Model):
    """Multiple images per listing. Min 1, max 20."""
    listing = models.ForeignKey(
        MachineListing, on_delete=models.CASCADE,
        related_name='images'
    )
    image = models.ImageField(upload_to='listings/images/')
    is_primary = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"Image {self.order} for {self.listing.title}"


# ─────────────────────────────────────────────
# LISTING DOCUMENTS
# ─────────────────────────────────────────────

class ListingDocument(models.Model):
    """RC Book, Insurance, Service History, etc."""
    DOC_TYPE_CHOICES = [
        ('rc_book', 'RC Book / Registration'),
        ('insurance', 'Insurance Certificate'),
        ('service_history', 'Service History'),
        ('inspection_report', 'Inspection Report'),
        ('purchase_invoice', 'Purchase Invoice'),
        ('other', 'Other'),
    ]

    listing = models.ForeignKey(
        MachineListing, on_delete=models.CASCADE,
        related_name='documents'
    )
    doc_type = models.CharField(max_length=30, choices=DOC_TYPE_CHOICES)
    file = models.FileField(upload_to='listings/documents/')
    is_verified = models.BooleanField(default=False)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.get_doc_type_display()} - {self.listing.title}"


# ─────────────────────────────────────────────
# INQUIRY (Seeker → Provider)
# ─────────────────────────────────────────────

class Inquiry(SoftDeleteModel):
    """Message from a seeker to a provider about a listing."""
    STATUS_CHOICES = [
        ('new', 'New'),
        ('contacted', 'Contacted'),
        ('negotiating', 'Negotiating'),
        ('closed_won', 'Closed - Won'),
        ('closed_lost', 'Closed - Lost'),
    ]

    listing = models.ForeignKey(
        MachineListing, on_delete=models.CASCADE,
        related_name='inquiries'
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='sent_inquiries'
    )
    message = models.TextField(
        help_text="Inquiry message"
    )
    budget = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True
    )
    timeline = models.CharField(
        max_length=100, blank=True, default='',
        help_text="e.g. 'Need within 2 weeks'"
    )
    contact_preference = models.CharField(
        max_length=50, blank=True, default='platform',
        help_text="platform / phone / whatsapp"
    )
    share_phone = models.BooleanField(
        default=False,
        help_text="Seeker consents to share phone with provider (Mistake #42)"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='new'
    )
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Inquiries"

    def __str__(self):
        return f"Inquiry from {self.sender.username} on {self.listing.title}"


class InquiryMessage(models.Model):
    """Messages within an inquiry thread (Blueprint §7.1)."""
    inquiry = models.ForeignKey(Inquiry, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    message = models.TextField()
    
    # Optional bargaining fields
    offered_price = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    is_system_msg = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"Msg from {self.sender.username} on Inquiry {self.inquiry_id}"


# ─────────────────────────────────────────────
# SAVED / BOOKMARKED LISTINGS
# ─────────────────────────────────────────────

class SavedListing(SoftDeleteModel):
    """User's bookmarked/saved listings."""
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='saved_listings'
    )
    listing = models.ForeignKey(
        MachineListing, on_delete=models.CASCADE,
        related_name='saved_by'
    )
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'listing')
        ordering = ['-saved_at']

    def __str__(self):
        return f"{self.user.username} saved {self.listing.title}"


# ─────────────────────────────────────────────
# LEGACY MODELS (kept for migration compatibility)
# Will be removed after data migration
# ─────────────────────────────────────────────

class Machine(models.Model):
    """DEPRECATED — Use MachineListing instead."""
    PRICE_TYPES = [('rent', 'Rent'), ('sell_used', 'Sell Used'), ('both', 'Both')]

    provider = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='machines')
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=100)
    brand = models.CharField(max_length=100)
    model_name = models.CharField(max_length=100)
    year = models.IntegerField()
    location = models.CharField(max_length=255)
    price_type = models.CharField(max_length=20, choices=PRICE_TYPES)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = False  # Don't create/alter this table anymore

    def __str__(self):
        return self.title


class OperatorProfile(SoftDeleteModel):
    """
    Expanded operator profile — Digital Work Passport (Blueprint §2.1).
    """
    AVAILABILITY_CHOICES = [
        ('available', 'Available Now'),
        ('available_from', 'Available From...'),
        ('employed', 'Currently Employed (Not Looking)'),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
        related_name='operator_profile'
    )
    
    # Skills & Machines
    primary_machine = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='primary_operators',
        help_text="The main machine the operator is skilled in"
    )
    experience_years = models.PositiveIntegerField(default=0)
    total_hours_logged = models.PositiveIntegerField(default=0, help_text="Total operating hours")
    
    # Identity & Bio
    bio = models.TextField(blank=True, default='', help_text="Mini-resume / experience summary")
    languages = models.JSONField(
        default=list, blank=True, 
        help_text="Languages spoken: ['Hindi', 'English']"
    )
    
    # Availability & Relocation
    status = models.CharField(
        max_length=20, choices=AVAILABILITY_CHOICES, default='available'
    )
    available_from = models.DateField(null=True, blank=True)
    willing_to_relocate = models.BooleanField(default=False)
    relocation_radius_km = models.PositiveIntegerField(null=True, blank=True)
    home_city = models.CharField(max_length=100, blank=True, default='')

    # Rates
    day_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    weekly_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    monthly_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Metrics
    total_hires_completed = models.PositiveIntegerField(default=0)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.00)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} - {self.primary_machine.name if self.primary_machine else 'Operator'}"


class Service(SoftDeleteModel):
    """Basic service — will be expanded in Sprint 5."""
    RATE_BASIS = [('per_hour', 'Per Hour'), ('per_job', 'Per Job')]

    provider = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='services')
    service_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    service_radius_km = models.IntegerField()
    location = models.CharField(max_length=255)
    rate_basis = models.CharField(max_length=20, choices=RATE_BASIS)
    rate = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.service_name


# ─────────────────────────────────────────────
# OPERATOR HIRE REQUEST (Employer → Operator)
# ─────────────────────────────────────────────

class HireRequest(SoftDeleteModel):
    """Bargaining-based hire request for machine operators (Blueprint §7)."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('counter', 'Counter-Offered'),
        ('declined', 'Declined'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    employer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='sent_hire_requests'
    )
    operator = models.ForeignKey(
        'OperatorProfile', on_delete=models.CASCADE,
        related_name='received_hire_requests'
    )
    
    # Machine requirements
    machine_category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        help_text="Machine type needed"
    )
    site_location = models.CharField(max_length=255, help_text="City or Site area")
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Rate Bargaining
    offered_rate = models.DecimalField(max_digits=10, decimal_places=2, help_text="Employer's offer")
    counter_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="Operator's counter")
    final_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rate_basis = models.CharField(max_length=20, choices=[('per_hour', 'Per Hour'), ('per_shift', 'Per Shift')], default='per_shift')
    
    # Logistics
    accommodation_provided = models.BooleanField(default=False)
    food_provided = models.BooleanField(default=False)
    travel_reimbursement = models.BooleanField(default=False)
    
    job_description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Reveal Logic (Mistake #101 - reveal contact only on accept)
    is_contact_revealed = models.BooleanField(default=False)
    revealed_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Hire Request: {self.employer.username} -> {self.operator.user.username}"


# ─────────────────────────────────────────────
# OPERATOR CERTIFICATION
# ─────────────────────────────────────────────

class OperatorCertification(models.Model):
    """NCVT, ITI, or other operator certifications."""
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]

    operator = models.ForeignKey(
        'OperatorProfile', on_delete=models.CASCADE,
        related_name='certifications'
    )
    cert_name = models.CharField(max_length=255, help_text="e.g. 'NCVT Excavator Operation'")
    cert_type = models.CharField(max_length=50, help_text="ncvt / iti / oem / other")
    document = models.FileField(upload_to='operators/certs/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    rejection_reason = models.TextField(blank=True)
    
    issued_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.cert_name} - {self.operator.user.username}"


# ─────────────────────────────────────────────
# DISPUTE SYSTEM
# ─────────────────────────────────────────────

class Dispute(models.Model):
    """Resolution system for inquiries or hire requests."""
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('under_review', 'Under Review'),
        ('resolved', 'Resolved'),
        ('cancelled', 'Cancelled'),
    ]

    # Flexible FK to either Inquiry or HireRequest
    inquiry = models.ForeignKey(Inquiry, on_delete=models.SET_NULL, null=True, blank=True)
    hire_request = models.ForeignKey(HireRequest, on_delete=models.SET_NULL, null=True, blank=True)
    
    raised_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reason = models.TextField()
    evidence_images = models.JSONField(default=list, blank=True, help_text="Cloudinary URLs")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    admin_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Dispute {self.id} (Status: {self.status})"


# ─────────────────────────────────────────────
# SEEKER REQUIREMENT (Wanted Board / Bidding)
# Blueprint §???? (Bidding Economy)
# ─────────────────────────────────────────────

class SeekerRequirement(SoftDeleteModel):
    """
    Allow seekers to post "Wanted" ads. Providers can then bid on these.
    (Mistake #X: Marketplace is two-sided; allow seekers to lead too).
    """
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('fulfilled', 'Fulfilled'),
        ('closed', 'Closed'),
        ('expired', 'Expired'),
    ]

    seeker = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='requirements'
    )
    machine_type = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        help_text="The type of machine needed"
    )
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100, blank=True, default='')
    
    description = models.TextField(help_text="Details about the requirement")
    budget_range = models.CharField(max_length=100, blank=True, default='', help_text="e.g. '₹2-3 Lakh'")
    timeline = models.CharField(max_length=100, help_text="e.g. 'Next 3 days'")
    
    is_urgent = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-is_urgent', '-created_at']

    def __str__(self):
        return f"Requirement: {self.machine_type.name} in {self.city}"


# ─────────────────────────────────────────────
# REVIEW SYSTEM (Mutual Rating)
# ─────────────────────────────────────────────

class Review(SoftDeleteModel):
    """
    Mutual rating system for all transactions.
    - Hirer reviews Operator (and vice versa)
    - Buyer reviews Seller
    """
    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='reviews_given'
    )
    reviewee = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='reviews_received'
    )
    
    # Context (One of these should be set)
    hire_request = models.ForeignKey(
        'HireRequest', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviews'
    )
    listing = models.ForeignKey(
        'MachineListing', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviews'
    )
    
    rating = models.PositiveSmallIntegerField(choices=RATING_CHOICES)
    comment = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('reviewer', 'reviewee', 'hire_request', 'listing')

    def __str__(self):
        return f"Review from {self.reviewer.username} to {self.reviewee.username} ({self.rating}★)"
# � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � 
# JOB BOARD (Provider -> Operator)
# � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � � 

class JobPost(SoftDeleteModel):
    """A job posted by a provider, specifically for operators to apply to."""
    STATUS_CHOICES = [
        ('open', 'Open'),
        ('filled', 'Filled'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    provider = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='job_posts',
        help_text="The provider needing an operator"
    )
    title = models.CharField(max_length=255, help_text="e.g. 'Needed Expert Excavator Operator'")
    machine_category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        help_text="Machine type the operator will use"
    )
    location = models.CharField(max_length=255, help_text="City or Site area")
    
    # Timing
    start_date = models.DateField(null=True, blank=True)
    duration = models.CharField(max_length=100, help_text="e.g. '3 days', '2 months'")
    
    # Compensation
    rate_offered = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    rate_basis = models.CharField(max_length=20, choices=[('per_hour', 'Per Hour'), ('per_shift', 'Per Shift'), ('per_month', 'Per Month')], default='per_shift')
    
    # Logistics
    accommodation_provided = models.BooleanField(default=False)
    food_provided = models.BooleanField(default=False)
    
    description = models.TextField(help_text="Details about the job role and site")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.location}"


class JobApplication(SoftDeleteModel):
    """An application from an operator to a specific Job Post."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('shortlisted', 'Shortlisted'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]

    job_post = models.ForeignKey(
        JobPost, on_delete=models.CASCADE,
        related_name='applications'
    )
    operator = models.ForeignKey(
        'OperatorProfile', on_delete=models.CASCADE,
        related_name='job_applications'
    )
    cover_message = models.TextField(blank=True, help_text="Optional message to provider")
    proposed_rate = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text="If operator wants to negotiate")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ('job_post', 'operator')

    def __str__(self):
        return f"{self.operator.user.username} -> {self.job_post.title}"
