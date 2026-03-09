from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_nested import routers as nested_routers
from .views import (
    CategoryViewSet, BrandViewSet, MachineListingViewSet,
    ListingImageViewSet, InquiryViewSet, SavedListingViewSet,
    OperatorProfileViewSet, ServiceViewSet,
    OperatorCertificationViewSet, HireRequestViewSet, SeekerRequirementViewSet,
    ReviewViewSet, JobPostViewSet, JobApplicationViewSet
)

router = DefaultRouter()
router.register(r'categories', CategoryViewSet, basename='category')
router.register(r'brands', BrandViewSet, basename='brand')
router.register(r'listings', MachineListingViewSet, basename='listing')
router.register(r'inquiries', InquiryViewSet, basename='inquiry')
router.register(r'saved', SavedListingViewSet, basename='saved')
router.register(r'operators', OperatorProfileViewSet, basename='operator')
router.register(r'operator-certs', OperatorCertificationViewSet, basename='operator-cert')
router.register(r'hire-requests', HireRequestViewSet, basename='hire-request')
router.register(r'requirements', SeekerRequirementViewSet, basename='requirement')
router.register(r'services', ServiceViewSet, basename='service')
router.register(r'reviews', ReviewViewSet, basename='review')
router.register(r'job-posts', JobPostViewSet, basename='job-post')
router.register(r'job-applications', JobApplicationViewSet, basename='job-application')

# Nested route: /api/listings/listings/{listing_pk}/images/
listing_router = nested_routers.NestedDefaultRouter(router, r'listings', lookup='listing')
listing_router.register(r'images', ListingImageViewSet, basename='listing-images')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(listing_router.urls)),
]
