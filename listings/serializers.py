import re
from rest_framework import serializers
from .models import (
    Category, Brand, MachineListing, ListingImage, ListingDocument,
    Inquiry, SavedListing,
    OperatorProfile, Service, HireRequest, OperatorCertification, SeekerRequirement,
    Review, JobPost, JobApplication
)


# ─────────────────────────────────────────────
# CATEGORY & BRAND (Existing)
# ─────────────────────────────────────────────

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'


class CategoryTreeSerializer(serializers.ModelSerializer):
    subcategories = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'icon', 'order', 'subcategories']

    def get_subcategories(self, obj):
        if obj.subcategories.exists():
            return CategoryTreeSerializer(obj.subcategories.all(), many=True).data
        return []


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = '__all__'


# ─────────────────────────────────────────────
# LISTING IMAGES & DOCUMENTS
# ─────────────────────────────────────────────

class ListingImageSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ListingImage
        fields = ['id', 'image', 'image_url', 'is_primary', 'order', 'uploaded_at']
        read_only_fields = ('uploaded_at',)

    def get_image_url(self, obj):
        if obj.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.image.url)
            return obj.image.url
        return None


class ListingDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingDocument
        fields = ['id', 'doc_type', 'file', 'is_verified', 'uploaded_at']
        read_only_fields = ('is_verified', 'uploaded_at')


# ─────────────────────────────────────────────
# MACHINE LISTING — Separate Read / Write
# ─────────────────────────────────────────────

class MachineListingListSerializer(serializers.ModelSerializer):
    """Compact serializer for search results / listing cards."""
    provider_name = serializers.ReadOnlyField(source='provider.username')
    brand_name = serializers.ReadOnlyField(source='brand.name')
    category_name = serializers.ReadOnlyField(source='category.name')
    primary_image = serializers.SerializerMethodField()
    image_count = serializers.SerializerMethodField()

    class Meta:
        model = MachineListing
        fields = [
            'id', 'slug', 'title', 'listing_type', 'condition',
            'brand_name', 'category_name', 'model_name', 'year_of_manufacture',
            'price', 'price_on_request', 'price_negotiable',
            'rent_rate_daily', 'rent_rate_monthly',
            'city', 'state',
            'short_description',
            'provider', 'provider_name', 'provider_type',
            'is_verified', 'is_featured',
            'views_count', 'inquiries_count',
            'primary_image', 'image_count',
            'created_at',
        ]

    def get_primary_image(self, obj):
        primary = obj.images.filter(is_primary=True).first()
        if not primary:
            primary = obj.images.first()
        if primary and primary.image:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(primary.image.url)
            return primary.image.url
        return None

    def get_image_count(self, obj):
        return obj.images.count()


class MachineListingDetailSerializer(serializers.ModelSerializer):
    """Full detail serializer for the listing detail page."""
    provider_name = serializers.ReadOnlyField(source='provider.username')
    provider_company = serializers.ReadOnlyField(source='provider.company_name')
    brand_name = serializers.ReadOnlyField(source='brand.name')
    brand_slug = serializers.ReadOnlyField(source='brand.slug')
    category_name = serializers.ReadOnlyField(source='category.name')
    category_slug = serializers.ReadOnlyField(source='category.slug')
    images = ListingImageSerializer(many=True, read_only=True)
    documents = ListingDocumentSerializer(many=True, read_only=True)

    class Meta:
        model = MachineListing
        exclude = ['is_deleted', 'deleted_at']


class MachineListingCreateSerializer(serializers.ModelSerializer):
    """Write serializer for creating/updating listings."""

    class Meta:
        model = MachineListing
        fields = [
            'title', 'listing_type', 'category', 'brand', 'model_name',
            'year_of_manufacture', 'condition', 'working_hours',
            'engine_brand', 'engine_power_hp', 'operating_weight_tons',
            'fuel_type', 'attachments', 'custom_specs',
            'price', 'price_on_request', 'price_negotiable',
            'rent_rate_daily', 'rent_rate_weekly', 'rent_rate_monthly',
            'security_deposit', 'min_rental_period', 'emi_available',
            'city', 'state', 'pin_code', 'latitude', 'longitude',
            'available_from', 'delivery_available', 'delivery_radius_km', 'delivery_charge',
            'video_url',
            'short_description', 'full_description', 'highlights', 'reason_for_sale',
            'provider_type',
        ]

    def validate(self, data):
        """
        Require at least one price field for non-draft listings.
        Rental listings need at least one rate.
        """
        listing_type = data.get('listing_type')
        price_on_request = data.get('price_on_request', False)

        if not price_on_request:
            if listing_type in ('new_sale', 'used_sale') and not data.get('price'):
                raise serializers.ValidationError(
                    "Price is required for sale listings (or enable 'Price on Request')."
                )
            if listing_type in ('rental', 'lease'):
                has_rate = any([
                    data.get('rent_rate_daily'),
                    data.get('rent_rate_weekly'),
                    data.get('rent_rate_monthly'),
                ])
                if not has_rate:
                    raise serializers.ValidationError(
                        "At least one rental rate is required for rental listings."
                    )
        return data

    def validate_short_description(self, value):
        """Strip phone numbers and emails (Mistake #2)."""
        if not value: return value
        cleaned = PHONE_PATTERN.sub('[phone removed]', value)
        cleaned = EMAIL_PATTERN.sub('[email removed]', cleaned)
        return cleaned

    def validate_full_description(self, value):
        """Strip phone numbers and emails (Mistake #2)."""
        if not value: return value
        cleaned = PHONE_PATTERN.sub('[phone removed]', value)
        cleaned = EMAIL_PATTERN.sub('[email removed]', cleaned)
        return cleaned


# ─────────────────────────────────────────────
# INQUIRY
# ─────────────────────────────────────────────

# Regex to detect phone numbers in messages (Mistake #39)
PHONE_PATTERN = re.compile(
    r'(\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}'  # Indian phone format
)
EMAIL_PATTERN = re.compile(
    r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
)


class InquirySerializer(serializers.ModelSerializer):
    sender_name = serializers.ReadOnlyField(source='sender.username')
    listing_title = serializers.ReadOnlyField(source='listing.title')

    class Meta:
        model = Inquiry
        fields = [
            'id', 'listing', 'sender', 'sender_name', 'listing_title',
            'message', 'budget', 'timeline', 'contact_preference',
            'share_phone', 'status', 'read_at', 'created_at',
        ]
        read_only_fields = ('sender', 'status', 'read_at', 'created_at')

    def validate_message(self, value):
        """Strip phone numbers and emails from inquiry messages (Mistake #39)."""
        cleaned = PHONE_PATTERN.sub('[phone removed]', value)
        cleaned = EMAIL_PATTERN.sub('[email removed]', cleaned)
        return cleaned


class InquiryUpdateSerializer(serializers.ModelSerializer):
    """For providers to update inquiry status."""
    class Meta:
        model = Inquiry
        fields = ['status']


# ─────────────────────────────────────────────
# SAVED LISTINGS
# ─────────────────────────────────────────────

class SavedListingSerializer(serializers.ModelSerializer):
    listing_detail = MachineListingListSerializer(source='listing', read_only=True)

    class Meta:
        model = SavedListing
        fields = ['id', 'listing', 'listing_detail', 'saved_at']
        read_only_fields = ('saved_at',)


# ─────────────────────────────────────────────
# WORKFORCE & REVIEW SYSTEM
# ─────────────────────────────────────────────

class ReviewSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.ReadOnlyField(source='reviewer.username')
    reviewee_name = serializers.ReadOnlyField(source='reviewee.username')

    class Meta:
        model = Review
        fields = [
            'id', 'reviewer', 'reviewer_name', 'reviewee', 'reviewee_name',
            'hire_request', 'listing', 'rating', 'comment', 'created_at'
        ]
        read_only_fields = ('reviewer', 'created_at')


class OperatorCertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = OperatorCertification
        fields = '__all__'
        read_only_fields = ('operator', 'status', 'uploaded_at')


class OperatorProfileSerializer(serializers.ModelSerializer):
    username = serializers.ReadOnlyField(source='user.username')
    primary_machine_name = serializers.ReadOnlyField(source='primary_machine.name')
    certifications = OperatorCertificationSerializer(many=True, read_only=True)

    class Meta:
        model = OperatorProfile
        fields = [
            'id', 'user', 'username', 'primary_machine', 'primary_machine_name',
            'experience_years', 'total_hours_logged', 'bio', 'languages',
            'status', 'available_from', 'willing_to_relocate', 'relocation_radius_km',
            'home_city', 'day_rate', 'weekly_rate', 'monthly_rate',
            'total_hires_completed', 'rating', 'certifications',
            'created_at', 'updated_at'
        ]
        read_only_fields = ('user', 'total_hires_completed', 'rating', 'created_at', 'updated_at')


class HireRequestSerializer(serializers.ModelSerializer):
    employer_name = serializers.ReadOnlyField(source='employer.username')
    operator_name = serializers.ReadOnlyField(source='operator.user.username')
    machine_category_name = serializers.ReadOnlyField(source='machine_category.name')

    class Meta:
        model = HireRequest
        fields = [
            'id', 'employer', 'employer_name', 'operator', 'operator_name',
            'machine_category', 'machine_category_name', 'site_location',
            'start_date', 'end_date', 'offered_rate', 'counter_rate',
            'final_rate', 'rate_basis', 'accommodation_provided',
            'food_provided', 'travel_reimbursement', 'job_description',
            'status', 'is_contact_revealed', 'revealed_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = (
            'employer', 'operator', 'status', 'is_contact_revealed', 
            'revealed_at', 'created_at', 'updated_at'
        )


class SeekerRequirementSerializer(serializers.ModelSerializer):
    seeker_name = serializers.ReadOnlyField(source='seeker.username')
    machine_type_name = serializers.ReadOnlyField(source='machine_type.name')

    class Meta:
        model = SeekerRequirement
        fields = [
            'id', 'seeker', 'seeker_name', 'machine_type', 'machine_type_name',
            'city', 'state', 'description', 'budget_range', 'timeline',
            'is_urgent', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ('seeker', 'status', 'created_at', 'updated_at')


class ServiceSerializer(serializers.ModelSerializer):
    provider_name = serializers.ReadOnlyField(source='provider.username')

    class Meta:
        model = Service
        fields = '__all__'
        read_only_fields = ('provider', 'created_at')


# ─────────────────────────────────────────────
# JOB BOARD (Provider -> Operator)
# ─────────────────────────────────────────────

class JobPostSerializer(serializers.ModelSerializer):
    provider_name = serializers.ReadOnlyField(source='provider.username')
    machine_category_name = serializers.ReadOnlyField(source='machine_category.name')

    class Meta:
        model = JobPost
        fields = [
            'id', 'provider', 'provider_name', 'title', 'machine_category', 
            'machine_category_name', 'location', 'start_date', 'duration',
            'rate_offered', 'rate_basis', 'accommodation_provided', 'food_provided',
            'description', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ('provider', 'created_at', 'updated_at')


class JobApplicationSerializer(serializers.ModelSerializer):
    operator_name = serializers.ReadOnlyField(source='operator.user.username')
    job_title = serializers.ReadOnlyField(source='job_post.title')

    class Meta:
        model = JobApplication
        fields = [
            'id', 'job_post', 'job_title', 'operator', 'operator_name',
            'cover_message', 'proposed_rate', 'status', 'created_at', 'updated_at'
        ]
        read_only_fields = ('operator', 'created_at', 'updated_at')
