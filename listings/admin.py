from django.contrib import admin
from .models import (
    Category, Brand, MachineListing, ListingImage,
    ListingDocument, Inquiry, SavedListing, OperatorProfile, Service,
    HireRequest, OperatorCertification, SeekerRequirement
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'slug', 'order', 'is_active')
    list_filter = ('is_active', 'parent')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'country', 'is_popular')
    list_filter = ('is_popular', 'country')
    search_fields = ('name',)


class ListingImageInline(admin.TabularInline):
    model = ListingImage
    extra = 1


class ListingDocumentInline(admin.TabularInline):
    model = ListingDocument
    extra = 0


@admin.register(MachineListing)
class MachineListingAdmin(admin.ModelAdmin):
    list_display = (
        'title', 'listing_type', 'brand', 'condition',
        'price', 'city', 'status', 'is_verified', 'is_featured',
        'views_count', 'created_at'
    )
    list_filter = ('listing_type', 'condition', 'status', 'is_verified', 'is_featured', 'is_deleted')
    search_fields = ('title', 'model_name', 'city', 'provider__username')
    readonly_fields = ('slug', 'views_count', 'inquiries_count', 'created_at', 'updated_at')
    inlines = [ListingImageInline, ListingDocumentInline]
    fieldsets = (
        ('Identity', {
            'fields': ('title', 'slug', 'listing_type', 'category', 'brand', 'model_name', 'year_of_manufacture')
        }),
        ('Condition & Specs', {
            'fields': ('condition', 'working_hours', 'engine_brand', 'engine_power_hp',
                       'operating_weight_tons', 'fuel_type', 'attachments', 'custom_specs')
        }),
        ('Pricing', {
            'fields': ('price', 'price_on_request', 'price_negotiable',
                       'rent_rate_daily', 'rent_rate_weekly', 'rent_rate_monthly',
                       'security_deposit', 'min_rental_period', 'emi_available')
        }),
        ('Location', {
            'fields': ('city', 'state', 'pin_code', 'latitude', 'longitude',
                       'available_from', 'delivery_available', 'delivery_radius_km', 'delivery_charge')
        }),
        ('Description', {
            'fields': ('short_description', 'full_description', 'highlights',
                       'reason_for_sale', 'video_url')
        }),
        ('Provider & Status', {
            'fields': ('provider', 'provider_type', 'status', 'is_verified', 'is_featured',
                       'views_count', 'inquiries_count', 'is_deleted', 'deleted_at')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Inquiry)
class InquiryAdmin(admin.ModelAdmin):
    list_display = ('listing', 'sender', 'status', 'budget', 'created_at', 'read_at')
    list_filter = ('status', 'created_at')
    search_fields = ('listing__title', 'sender__username', 'message')
    readonly_fields = ('created_at',)


@admin.register(SavedListing)
class SavedListingAdmin(admin.ModelAdmin):
    list_display = ('user', 'listing', 'saved_at')


@admin.register(OperatorProfile)
class OperatorProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'primary_machine', 'experience_years', 'status', 'day_rate', 'home_city')
    list_filter = ('status', 'willing_to_relocate', 'primary_machine')
    search_fields = ('user__username', 'home_city', 'bio')


@admin.register(HireRequest)
class HireRequestAdmin(admin.ModelAdmin):
    list_display = ('employer', 'operator', 'machine_category', 'status', 'offered_rate', 'is_contact_revealed')
    list_filter = ('status', 'is_contact_revealed', 'created_at')
    search_fields = ('employer__username', 'operator__user__username', 'site_location')


@admin.register(OperatorCertification)
class OperatorCertificationAdmin(admin.ModelAdmin):
    list_display = ('operator', 'cert_name', 'cert_type', 'status', 'uploaded_at')
    list_filter = ('status', 'cert_type')
    search_fields = ('operator__user__username', 'cert_name')


@admin.register(SeekerRequirement)
class SeekerRequirementAdmin(admin.ModelAdmin):
    list_display = ('machine_type', 'seeker', 'city', 'status', 'is_urgent', 'created_at')
    list_filter = ('status', 'is_urgent', 'created_at')
    search_fields = ('seeker__username', 'machine_type__name', 'city', 'description')


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('service_name', 'provider', 'rate')
