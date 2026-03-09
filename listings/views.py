from django.db.models import Q, Avg
from django.utils import timezone
import re
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser

from .models import (
    Category, Brand, MachineListing, ListingImage, Inquiry, SavedListing,
    OperatorProfile, Service, HireRequest, OperatorCertification, SeekerRequirement,
    Review, JobPost, JobApplication
)
from .serializers import (
    CategorySerializer, CategoryTreeSerializer, BrandSerializer,
    MachineListingListSerializer, MachineListingDetailSerializer, MachineListingCreateSerializer,
    ListingImageSerializer, InquirySerializer, InquiryUpdateSerializer,
    SavedListingSerializer,
    OperatorProfileSerializer, ServiceSerializer,
    HireRequestSerializer, OperatorCertificationSerializer, SeekerRequirementSerializer,
    ReviewSerializer, JobPostSerializer, JobApplicationSerializer
)


# ─────────────────────────────────────────────
# PERMISSIONS
# ─────────────────────────────────────────────

class IsOwnerOrReadOnly(permissions.BasePermission):
    """Only the listing owner can edit/delete."""
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if hasattr(obj, 'provider'):
            return obj.provider == request.user
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'sender'):
            return obj.sender == request.user
        if hasattr(obj, 'reviewer'):
            return obj.reviewer == request.user
        return False


class IsListingOwner(permissions.BasePermission):
    """For inquiry updates — only the listing provider can change status."""
    def has_object_permission(self, request, view, obj):
        return obj.listing.provider == request.user


# ─────────────────────────────────────────────
# CATEGORY & BRAND (Existing)
# ─────────────────────────────────────────────

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.filter(is_active=True).order_by('order', 'name')

    def get_serializer_class(self):
        if self.action == 'list':
            return CategoryTreeSerializer
        return CategorySerializer

    def get_queryset(self):
        if self.action == 'list':
            return self.queryset.filter(parent__isnull=True)
        return self.queryset


class BrandViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Brand.objects.all().order_by('-is_popular', 'name')
    serializer_class = BrandSerializer
    permission_classes = [permissions.AllowAny]


# ─────────────────────────────────────────────
# MACHINE LISTING (Full Search + CRUD)
# ─────────────────────────────────────────────

class MachineListingViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return MachineListingDetailSerializer
        if self.action in ('create', 'update', 'partial_update'):
            return MachineListingCreateSerializer
        return MachineListingListSerializer

    def get_queryset(self):
        qs = MachineListing.objects.filter(is_deleted=False)

        if self.action == 'list':
            qs = qs.filter(status='active')

        params = self.request.query_params

        q = params.get('q', '').strip()
        
        # AI NLP Parsing (agentlogic.md Feature 3)
        nl_filters = self._parse_nl_query(q) if q else {}
        
        if nl_filters.get('clean_q'):
            q = nl_filters['clean_q']
            qs = qs.filter(
                Q(title__icontains=q) |
                Q(model_name__icontains=q) |
                Q(brand__name__icontains=q) |
                Q(category__name__icontains=q) |
                Q(short_description__icontains=q) |
                Q(city__icontains=q)
            )
        elif q:
             qs = qs.filter(
                Q(title__icontains=q) |
                Q(model_name__icontains=q) |
                Q(brand__name__icontains=q) |
                Q(category__name__icontains=q) |
                Q(short_description__icontains=q) |
                Q(city__icontains=q)
            )

        category_id = params.get('category') or nl_filters.get('category')
        if category_id:
            try:
                cat = Category.objects.get(id=int(category_id))
                descendant_ids = self._get_descendant_ids(cat)
                qs = qs.filter(category_id__in=descendant_ids)
            except (Category.DoesNotExist, ValueError):
                pass

        listing_type = params.get('type')
        if listing_type:
            qs = qs.filter(listing_type=listing_type)

        city = params.get('city') or nl_filters.get('city')
        if city:
            qs = qs.filter(city__icontains=city)

        state = params.get('state')
        if state:
            qs = qs.filter(state__icontains=state)

        brand_ids = params.get('brand')
        if brand_ids:
            ids = [int(x) for x in brand_ids.split(',') if x.isdigit()]
            if ids:
                qs = qs.filter(brand_id__in=ids)

        condition = params.get('condition')
        if condition:
            qs = qs.filter(condition=condition)

        price_min = params.get('price_min')
        if price_min:
            qs = qs.filter(price__gte=price_min)

        price_max = params.get('price_max') or nl_filters.get('price_max')
        if price_max:
            qs = qs.filter(price__lte=price_max)

        year_min = params.get('year_min') or nl_filters.get('year_min')
        if year_min:
            qs = qs.filter(year_of_manufacture__gte=int(year_min))

        year_max = params.get('year_max')
        if year_max:
            qs = qs.filter(year_of_manufacture__lte=int(year_max))

        fuel = params.get('fuel')
        if fuel:
            qs = qs.filter(fuel_type=fuel)

        if params.get('verified') == 'true':
            qs = qs.filter(is_verified=True)

        if params.get('with_photos') == 'true':
            qs = qs.filter(images__isnull=False).distinct()

        if params.get('featured') == 'true':
            qs = qs.filter(is_featured=True)

        if params.get('delivery') == 'true':
            qs = qs.filter(delivery_available=True)

        if params.get('emi') == 'true':
            qs = qs.filter(emi_available=True)

        sort = params.get('sort', '-created_at')
        sort_map = {
            'newest': '-created_at',
            'oldest': 'created_at',
            'price_low': 'price',
            'price_high': '-price',
            'most_viewed': '-views_count',
            'most_inquired': '-inquiries_count',
        }
        order_by = sort_map.get(sort, '-created_at')
        qs = qs.order_by(order_by)

        return qs.select_related('category', 'brand', 'provider').prefetch_related('images')

    def _parse_nl_query(self, query):
        """
        AI Search Assistant: Parses NL queries into structured filters.
        Example: "excavator in pune under 25L"
        """
        filters = {}
        clean_q = query.lower()

        # Extract Price (under 25L, below 500000)
        price_match = re.search(r'(?:under|below|less than)\s*₹?\s*(\d+)\s*(l|k|cr)?', clean_q)
        if price_match:
            val = int(price_match.group(1))
            unit = price_match.group(2)
            if unit == 'l': val *= 100000
            elif unit == 'k': val *= 1000
            elif unit == 'cr': val *= 10000000
            filters['price_max'] = val
            clean_q = clean_q.replace(price_match.group(0), '')

        # Extract City (in Pune, at Mumbai)
        city_match = re.search(r'(?:in|at|near)\s+([a-zA-Z]+)', clean_q)
        if city_match:
            filters['city'] = city_match.group(1).strip()
            clean_q = clean_q.replace(city_match.group(0), '')

        # Extract Year (after 2020, 2022 model)
        year_match = re.search(r'(?:after|since|model)\s+(\d{4})', clean_q)
        if year_match:
            filters['year_min'] = int(year_match.group(1))
            clean_q = clean_q.replace(year_match.group(0), '')

        filters['clean_q'] = clean_q.strip()
        return filters

    def _get_descendant_ids(self, category):
        ids = [category.id]
        for child in category.subcategories.filter(is_active=True):
            ids.extend(self._get_descendant_ids(child))
        return ids

    def perform_create(self, serializer):
        serializer.save(provider=self.request.user, status='under_review')

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        MachineListing.objects.filter(pk=instance.pk).update(
            views_count=instance.views_count + 1
        )
        instance.refresh_from_db()
        serializer = self.get_serializer(instance)
        return Response(serializer.data)

    def perform_destroy(self, instance):
        instance.is_deleted = True
        instance.deleted_at = timezone.now()
        instance.save(update_fields=['is_deleted', 'deleted_at'])

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_listings(self, request):
        qs = MachineListing.objects.filter(
            provider=request.user, is_deleted=False
        ).order_by('-created_at')
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = MachineListingListSerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = MachineListingListSerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)


# ─────────────────────────────────────────────
# LISTING IMAGE UPLOAD
# ─────────────────────────────────────────────

class ListingImageViewSet(viewsets.ModelViewSet):
    serializer_class = ListingImageSerializer
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        listing_id = self.kwargs.get('listing_pk')
        return ListingImage.objects.filter(listing_id=listing_id)

    def perform_create(self, serializer):
        listing_id = self.kwargs.get('listing_pk')
        listing = MachineListing.objects.get(
            id=listing_id, provider=self.request.user
        )
        is_first = listing.images.count() == 0
        serializer.save(listing=listing, is_primary=is_first)


# ─────────────────────────────────────────────
# INQUIRY
# ─────────────────────────────────────────────

class InquiryViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_class(self):
        if self.action in ('update', 'partial_update'):
            return InquiryUpdateSerializer
        return InquirySerializer

    def get_queryset(self):
        user = self.request.user
        return Inquiry.objects.filter(
            Q(listing__provider=user) | Q(sender=user)
        ).select_related('listing', 'sender').order_by('-created_at')

    def perform_create(self, serializer):
        inquiry = serializer.save(sender=self.request.user)
        MachineListing.objects.filter(pk=inquiry.listing_id).update(
            inquiries_count=inquiry.listing.inquiries_count + 1
        )

    @action(detail=False, methods=['get'])
    def received(self, request):
        qs = Inquiry.objects.filter(
            listing__provider=request.user
        ).select_related('listing', 'sender').order_by('-created_at')
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = InquirySerializer(page, many=True, context={'request': request})
            return self.get_paginated_response(serializer.data)
        serializer = InquirySerializer(qs, many=True, context={'request': request})
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        inquiry = self.get_object()
        if inquiry.listing.provider != request.user:
            return Response(
                {'detail': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN
            )
        inquiry.read_at = timezone.now()
        inquiry.save(update_fields=['read_at'])
        return Response({'status': 'marked as read'})


# ─────────────────────────────────────────────
# SAVED LISTINGS
# ─────────────────────────────────────────────

class SavedListingViewSet(viewsets.ModelViewSet):
    serializer_class = SavedListingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return SavedListing.objects.filter(
            user=self.request.user
        ).select_related('listing', 'listing__brand', 'listing__category', 'listing__provider')

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['post'])
    def toggle(self, request):
        listing_id = request.data.get('listing_id')
        if not listing_id:
            return Response(
                {'detail': 'listing_id is required'}, status=status.HTTP_400_BAD_REQUEST
            )
        saved, created = SavedListing.objects.get_or_create(
            user=request.user, listing_id=listing_id
        )
        if not created:
            saved.delete()
            return Response({'status': 'unsaved', 'is_saved': False})
        return Response({'status': 'saved', 'is_saved': True}, status=status.HTTP_201_CREATED)


# ─────────────────────────────────────────────
# WORKFORCE & ECONOMY
# ─────────────────────────────────────────────

class OperatorProfileViewSet(viewsets.ModelViewSet):
    queryset = OperatorProfile.objects.all().select_related('user', 'primary_machine')
    serializer_class = OperatorProfileSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params

        machine_id = params.get('machine_type')
        if machine_id:
            qs = qs.filter(primary_machine_id=machine_id)

        city = params.get('city')
        if city:
            qs = qs.filter(home_city__icontains=city)

        exp = params.get('min_exp')
        if exp and exp.isdigit():
            qs = qs.filter(experience_years__gte=int(exp))

        status_param = params.get('status')
        if status_param:
            qs = qs.filter(status=status_param)

        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        profile, created = OperatorProfile.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(profile)
        return Response(serializer.data)


class OperatorCertificationViewSet(viewsets.ModelViewSet):
    serializer_class = OperatorCertificationSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return OperatorCertification.objects.filter(operator__user=self.request.user)

    def perform_create(self, serializer):
        profile = getattr(self.request.user, 'operator_profile', None)
        if not profile:
            raise serializers.ValidationError("You need an operator profile first.")
        serializer.save(operator=profile)


class HireRequestViewSet(viewsets.ModelViewSet):
    serializer_class = HireRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return HireRequest.objects.filter(
            Q(employer=user) | Q(operator__user=user)
        ).select_related('employer', 'operator__user', 'machine_category')

    def perform_create(self, serializer):
        serializer.save(employer=self.request.user, status='pending')

    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        instance = self.get_object()
        user = request.user
        
        if instance.operator.user != user:
            return Response({'detail': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        action_type = request.data.get('action')
        
        if action_type == 'accept':
            instance.status = 'accepted'
            instance.final_rate = instance.counter_rate or instance.offered_rate
            instance.is_contact_revealed = True
            instance.revealed_at = timezone.now()
        elif action_type == 'counter':
            rate = request.data.get('counter_rate')
            if not rate:
                return Response({'detail': 'Counter rate required'}, status=status.HTTP_400_BAD_REQUEST)
            instance.status = 'counter'
            instance.counter_rate = rate
        elif action_type == 'decline':
            instance.status = 'declined'
        else:
            return Response({'detail': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)
            
        instance.save()
        return Response(self.get_serializer(instance).data)

    @action(detail=True, methods=['post'])
    def employer_decision(self, request, pk=None):
        instance = self.get_object()
        if instance.employer != request.user:
            return Response({'detail': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        if instance.status != 'counter':
            return Response({'detail': 'No counter offer to decide on'}, status=status.HTTP_400_BAD_REQUEST)
            
        action_type = request.data.get('action')
        
        if action_type == 'accept':
            instance.status = 'accepted'
            instance.final_rate = instance.counter_rate
            instance.is_contact_revealed = True
            instance.revealed_at = timezone.now()
        elif action_type == 'decline':
            instance.status = 'declined'
        else:
            return Response({'detail': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)
            
        instance.save()
        return Response(self.get_serializer(instance).data)


class SeekerRequirementViewSet(viewsets.ModelViewSet):
    serializer_class = SeekerRequirementSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        qs = SeekerRequirement.objects.filter(is_deleted=False).order_by('-is_urgent', '-created_at')
        params = self.request.query_params
        
        city = params.get('city')
        if city:
            qs = qs.filter(city__icontains=city)
            
        machine_type = params.get('machine_type')
        if machine_type:
            qs = qs.filter(machine_type_id=machine_type)
            
        return qs

    def perform_create(self, serializer):
        serializer.save(seeker=self.request.user, status='active')


class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all().order_by('-created_at')
    serializer_class = ServiceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(provider=self.request.user)


# ─────────────────────────────────────────────
# REVIEW SYSTEM
# ─────────────────────────────────────────────

class ReviewViewSet(viewsets.ModelViewSet):
    """
    Mutual rating system. Users can review each other after transactions.
    """
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        reviewee_id = self.request.query_params.get('reviewee')
        if reviewee_id:
            qs = qs.filter(reviewee_id=reviewee_id)
        return qs

    def perform_create(self, serializer):
        reviewee_id = self.request.data.get('reviewee')
        # Prevent self-review
        if int(reviewee_id) == self.request.user.id:
            raise serializers.ValidationError("You cannot review yourself.")
        
        review = serializer.save(reviewer=self.request.user)
        
        # Update reviewee's rating (Operator specific for now)
        try:
            operator_profile = OperatorProfile.objects.get(user_id=review.reviewee_id)
            avg_rating = Review.objects.filter(reviewee_id=review.reviewee_id).aggregate(Avg('rating'))['rating__avg']
            operator_profile.rating = avg_rating
            operator_profile.save(update_fields=['rating'])
        except OperatorProfile.DoesNotExist:
            pass


# ─────────────────────────────────────────────
# JOB BOARD (Provider -> Operator)
# ─────────────────────────────────────────────

class JobPostViewSet(viewsets.ModelViewSet):
    """
    Providers post jobs; Operators view and apply to them.
    """
    queryset = JobPost.objects.filter(is_deleted=False).select_related('provider', 'machine_category')
    serializer_class = JobPostSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]

    def get_queryset(self):
        qs = super().get_queryset()
        params = self.request.query_params
        
        # Filter by status
        status_param = params.get('status', 'open')
        if status_param != 'all':
            qs = qs.filter(status=status_param)
            
        # Optional: Provider filtering their own jobs
        provider_id = params.get('provider')
        if provider_id:
            qs = qs.filter(provider_id=provider_id)
            
        machine_cat = params.get('category')
        if machine_cat:
            qs = qs.filter(machine_category_id=machine_cat)
            
        city = params.get('city')
        if city:
            qs = qs.filter(location__icontains=city)
            
        return qs

    def perform_create(self, serializer):
        serializer.save(provider=self.request.user)


class JobApplicationViewSet(viewsets.ModelViewSet):
    """
    Operators apply for Job Posts. Providers manage these applications.
    """
    queryset = JobApplication.objects.filter(is_deleted=False).select_related('job_post', 'operator', 'operator__user')
    serializer_class = JobApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        
        # Determine if user is looking at applications they sent (operator) or received (provider)
        if hasattr(user, 'operator_profile'):
            # Operator seeing their applications
            qs = qs.filter(operator=user.operator_profile)
        else:
            # Provider seeing applications to their jobs
            qs = qs.filter(job_post__provider=user)
            
        job_id = self.request.query_params.get('job_id')
        if job_id:
            qs = qs.filter(job_post_id=job_id)
            
        return qs

    def perform_create(self, serializer):
        profile = getattr(self.request.user, 'operator_profile', None)
        if not profile:
            raise serializers.ValidationError("Only registered operators can apply for jobs.")
        serializer.save(operator=profile)

    @action(detail=True, methods=['post'])
    def respond(self, request, pk=None):
        """Provider accepts/shortlists/rejects application"""
        application = self.get_object()
        if application.job_post.provider != request.user:
            return Response({"detail": "Not authorized to manage this application."}, status=status.HTTP_403_FORBIDDEN)
            
        action_type = request.data.get('action')
        if action_type in ['shortlisted', 'accepted', 'rejected']:
            application.status = action_type
            application.save()
            return Response(self.get_serializer(application).data)
            
        return Response({"detail": "Invalid action parameter. Use shortlisted, accepted, or rejected."}, status=status.HTTP_400_BAD_REQUEST)
