"""
Seed sample machine listings for development/testing.
Usage: python manage.py seed_listings
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from listings.models import Category, Brand, MachineListing

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed sample machine listings for development'

    def handle(self, *args, **options):
        # Ensure we have a test provider user
        provider, created = User.objects.get_or_create(
            username='demo_provider',
            defaults={
                'email': 'provider@yantrasetu.com',
                'is_provider': True,
                'company_name': 'Delhi Heavy Equipment Pvt Ltd',
            }
        )
        if created:
            provider.set_password('demo1234')
            provider.save()
            self.stdout.write(self.style.SUCCESS(f'Created demo provider: demo_provider / demo1234'))

        # Get some categories and brands
        categories = list(Category.objects.filter(subcategories__isnull=True, is_active=True)[:6])
        brands = list(Brand.objects.all()[:6])

        if not categories or not brands:
            self.stdout.write(self.style.ERROR('Run seed_taxonomy first!'))
            return

        # Sample listings data
        samples = [
            {
                'title': f'{2022} JCB 3DX Super Backhoe Loader',
                'listing_type': 'used_sale',
                'model_name': '3DX Super',
                'year_of_manufacture': 2022,
                'condition': 'excellent',
                'working_hours': 3200,
                'engine_power_hp': 92,
                'fuel_type': 'diesel',
                'price': 2850000,
                'city': 'Delhi',
                'state': 'Delhi NCR',
                'short_description': 'Well-maintained backhoe loader, single owner, all documents available',
                'full_description': 'Selling my JCB 3DX Super backhoe loader. Single owner since purchase. Regularly serviced at authorized JCB service center. All original documents including RC book and insurance available. Tires in good condition (80% life remaining). AC cabin.',
                'highlights': ['Single Owner', 'Service History Available', 'AC Cabin', 'Original Documents'],
                'reason_for_sale': 'Upgrading to newer model',
                'provider_type': 'private_owner',
                'status': 'active',
                'delivery_available': True,
                'delivery_radius_km': 200,
                'price_negotiable': True,
            },
            {
                'title': f'{2023} TATA Hitachi EX200 Excavator',
                'listing_type': 'rental',
                'model_name': 'EX200 LC',
                'year_of_manufacture': 2023,
                'condition': 'excellent',
                'working_hours': 1500,
                'engine_power_hp': 148,
                'operating_weight_tons': 20.5,
                'fuel_type': 'diesel',
                'rent_rate_daily': 15000,
                'rent_rate_monthly': 350000,
                'security_deposit': 100000,
                'min_rental_period': '1 week',
                'city': 'Mumbai',
                'state': 'Maharashtra',
                'short_description': 'Hydraulic excavator available for rent with operator',
                'full_description': 'TATA Hitachi EX200 excavator available for rent. Comes with experienced operator. Suitable for earthmoving, trenching, and foundation work. Well maintained machine in excellent working condition.',
                'highlights': ['Operator Included', 'Low Hours', 'Well Maintained'],
                'provider_type': 'rental_company',
                'status': 'active',
                'delivery_available': True,
                'delivery_radius_km': 100,
            },
            {
                'title': f'{2024} Schwing Stetter Self-Loading Concrete Mixer',
                'listing_type': 'new_sale',
                'model_name': 'SLM 4600',
                'year_of_manufacture': 2024,
                'condition': 'new',
                'engine_power_hp': 75,
                'fuel_type': 'diesel',
                'price': 4200000,
                'city': 'Bangalore',
                'state': 'Karnataka',
                'short_description': 'Brand new self-loading concrete mixer, ready for delivery',
                'full_description': 'Brand new Schwing Stetter Self-Loading Concrete Mixer with full warranty. 4.6 cubic meter capacity. Ideal for construction sites. EMI options available through authorized finance partners.',
                'highlights': ['Brand New', 'Full Warranty', 'EMI Available', 'Ready Stock'],
                'provider_type': 'dealer',
                'status': 'active',
                'emi_available': True,
            },
            {
                'title': f'{2021} L&T Komatsu PC210 Excavator',
                'listing_type': 'used_sale',
                'model_name': 'PC210',
                'year_of_manufacture': 2021,
                'condition': 'good',
                'working_hours': 5800,
                'engine_power_hp': 155,
                'operating_weight_tons': 21.0,
                'fuel_type': 'diesel',
                'price': 3200000,
                'city': 'Chennai',
                'state': 'Tamil Nadu',
                'short_description': 'Komatsu PC210 with low hours, available immediately',
                'full_description': 'L&T Komatsu PC210 hydraulic excavator. Machine has been used primarily in road construction projects. Undercarriage in good condition. Bucket attachment included.',
                'highlights': ['Good Undercarriage', 'Bucket Included', 'Service Records'],
                'provider_type': 'private_owner',
                'status': 'active',
                'price_negotiable': True,
            },
            {
                'title': f'{2023} ACE FX150 Mobile Crane',
                'listing_type': 'rental',
                'model_name': 'FX150',
                'year_of_manufacture': 2023,
                'condition': 'excellent',
                'engine_power_hp': 125,
                'fuel_type': 'diesel',
                'rent_rate_daily': 25000,
                'rent_rate_monthly': 550000,
                'security_deposit': 200000,
                'city': 'Hyderabad',
                'state': 'Telangana',
                'short_description': '15 ton mobile crane for rent, experienced operator available',
                'full_description': 'ACE 15 ton mobile crane available for rent. Perfect for construction, industrial lifting, and infrastructure projects. Experienced certified crane operator can be provided on request.',
                'highlights': ['15 Ton Capacity', 'Certified Operator', 'All India Permit'],
                'provider_type': 'rental_company',
                'status': 'active',
            },
            {
                'title': f'{2020} Mahindra 575 DI Tractor',
                'listing_type': 'used_sale',
                'model_name': '575 DI',
                'year_of_manufacture': 2020,
                'condition': 'good',
                'working_hours': 4500,
                'engine_power_hp': 47,
                'fuel_type': 'diesel',
                'price': 480000,
                'city': 'Pune',
                'state': 'Maharashtra',
                'short_description': 'Well-maintained tractor, great for farming and light construction',
                'full_description': 'Mahindra 575 DI tractor in good working condition. Used for farming. Power steering, good tires. All documents up to date.',
                'highlights': ['Power Steering', 'Good Tires', 'Documents Clear'],
                'reason_for_sale': 'Upgrading to higher HP model',
                'provider_type': 'private_owner',
                'status': 'active',
                'price_negotiable': True,
            },
        ]

        created_count = 0
        for i, data in enumerate(samples):
            cat = categories[i % len(categories)]
            brand = brands[i % len(brands)]

            listing, created = MachineListing.objects.get_or_create(
                title=data['title'],
                defaults={
                    **data,
                    'category': cat,
                    'brand': brand,
                    'provider': provider,
                }
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Created {created_count} sample listings (total: {MachineListing.objects.count()})'
        ))
