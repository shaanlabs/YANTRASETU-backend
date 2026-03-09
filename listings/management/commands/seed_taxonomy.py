import json
from django.core.management.base import BaseCommand
from listings.models import Category, Brand

class Command(BaseCommand):
    help = 'Seeds the database with root categories, subcategories, machine types, and brands'

    def handle(self, *args, **kwargs):
        self.seed_categories()
        self.seed_brands()
        self.stdout.write(self.style.SUCCESS('Successfully seeded full taxonomy'))

    def seed_categories(self):
        categories_data = [
            {
                "name": "Construction Machinery", "slug": "construction", "icon": "tractor",
                "subcategories": [
                    {
                        "name": "Earthmoving", "slug": "earthmoving",
                        "types": [
                            "Excavator", "Backhoe Loader", "Crawler Excavator", "Skid Steer Loader",
                            "Mini Excavator", "Trencher", "Scraper", "Wheeled Excavator",
                            "Long Reach Excavator", "Dragline Excavator"
                        ]
                    },
                    {
                        "name": "Lifting & Hoisting", "slug": "lifting",
                        "types": [
                            "Tower Crane", "Mobile Crane", "Crawler Crane", "Rough Terrain Crane",
                            "Truck Mounted Crane", "Hydraulic Crane", "Telescopic Handler",
                            "Man Lift", "Scissors Lift", "Aerial Work Platform", "Hoist", "Gantry Crane"
                        ]
                    },
                    {
                        "name": "Compaction & Paving", "slug": "compaction",
                        "types": [
                            "Vibratory Roller", "Pneumatic Roller", "Tandem Roller", "Static Roller",
                            "Plate Compactor", "Sheep Foot Roller", "Trench Roller", "Rammer"
                        ]
                    },
                    {
                        "name": "Concrete Equipment", "slug": "concrete",
                        "types": [
                            "Transit Mixer", "Batching Plant", "Concrete Pump", "Boom Placer",
                            "RMC Plant", "Shotcrete Machine", "Concrete Mixer", "Paver Finisher",
                            "Concrete Pumping Truck"
                        ]
                    },
                    {
                        "name": "Drilling & Piling", "slug": "drilling",
                        "types": [
                            "Piling Rig", "Rotary Drilling Rig", "Horizontal Directional Drill",
                            "Casing Oscillator", "Auger Crane", "Water Well Drill"
                        ]
                    }
                ]
            },
            {
                "name": "Road Building", "slug": "road-building", "icon": "truck",
                "subcategories": [
                    {
                        "name": "Asphalt Works", "slug": "asphalt",
                        "types": [
                            "Asphalt Paver", "Bitumen Sprayer", "Asphalt Drum Mix Plant",
                            "Asphalt Recycler", "Chip Spreader", "Hot Mix Plant"
                        ]
                    },
                    {
                        "name": "Road Making", "slug": "road-making",
                        "types": [
                            "Motor Grader", "Cold Milling Machine", "Slip Form Paver",
                            "Kerb Laying Machine", "Road Sweeper", "Soil Stabilizer"
                        ]
                    }
                ]
            },
            {
                "name": "Agriculture Machinery", "slug": "agriculture", "icon": "leaf",
                "subcategories": [
                    {
                        "name": "Tractors", "slug": "tractors",
                        "types": [
                            "Utility Tractor", "Compact Tractor", "Row Crop Tractor",
                            "4WD Tractor", "Power Tiller", "Mini Tractor"
                        ]
                    },
                    {
                        "name": "Harvesting", "slug": "harvesting",
                        "types": [
                            "Combine Harvester", "Paddy Cutter", "Sugarcane Harvester",
                            "Maize Picker", "Groundnut Digger", "Potato Harvester", "Cotton Picker"
                        ]
                    },
                    {
                        "name": "Tillage & Sowing", "slug": "tillage",
                        "types": [
                            "Rotavator", "Plough", "Cultivator", "Seed Drill", "Disc Harrow",
                            "Laser Land Leveler", "Sprayer"
                        ]
                    }
                ]
            },
            {
                "name": "Material Handling", "slug": "material-handling", "icon": "package",
                "subcategories": [
                    {
                        "name": "Warehouse", "slug": "warehouse",
                        "types": [
                            "Forklift Diesel", "Forklift Electric", "Reach Truck",
                            "Order Picker", "Stacker", "Pallet Truck", "AGV"
                        ]
                    },
                    {
                        "name": "Industrial", "slug": "industrial",
                        "types": [
                            "Side Loader", "Reach Stacker", "Empty Container Handler",
                            "Terminal Tractor", "Tow Tug"
                        ]
                    }
                ]
            },
            {
                "name": "Mining Equipment", "slug": "mining", "icon": "mountain",
                "subcategories": [
                    {
                        "name": "Surface Mining", "slug": "surface-mining",
                        "types": [
                            "Surface Miner", "Blast Hole Drill", "Rope Shovel", "Rock Breaker",
                            "Dump Truck Rigid", "Articulated Dump Truck"
                        ]
                    },
                    {
                        "name": "Processing", "slug": "processing",
                        "types": [
                            "Crushing Plant", "Screening Plant", "Mobile Crusher", "Conveyor System"
                        ]
                    }
                ]
            }
        ]

        # Use all_objects to bypass the SoftDelete default manager during seeding
        from listings.models import MachineListing
        if MachineListing.objects.exists():
            self.stdout.write(self.style.WARNING('Listings exist. Skipping hard-delete of categories to avoid ProtectedError.'))
            if Category.objects.exists():
                return # Already seeded
        else:
            Category.all_objects.all().hard_delete()
        
        root_order = 1
        for root_data in categories_data:
            root = Category.objects.create(
                name=root_data['name'], 
                slug=root_data['slug'], 
                icon=root_data['icon'], 
                order=root_order
            )
            root_order += 1
            
            sub_order = 1
            for sub_data in root_data.get('subcategories', []):
                sub = Category.objects.create(
                    name=sub_data['name'], 
                    slug=f"{root.slug}-{sub_data['slug']}", 
                    parent=root, 
                    order=sub_order
                )
                sub_order += 1
                
                type_order = 1
                for type_name in sub_data.get('types', []):
                    type_slug = slugify(type_name)
                    Category.objects.create(
                        name=type_name, 
                        slug=f"{sub.slug}-{type_slug}", 
                        parent=sub, 
                        order=type_order
                    )
                    type_order += 1
                    
        self.stdout.write(self.style.SUCCESS(f'Seeded {Category.all_objects.count()} categories and machine types'))

    def seed_brands(self):
        brands_data = [
            # Heavy Earthmoving
            "Caterpillar", "Komatsu", "Hitachi", "Volvo CE", "Liebherr", "Sany", "XCMG", 
            "JCB", "Doosan", "Hyundai CE", "Terex", "LiuGong", "Case", "Kobelco", "Bobcat",
            
            # Agriculture
            "John Deere", "Mahindra", "Kubota", "Massey Ferguson", "New Holland",
            "Escorts", "Tafe", "Sonalika", "Swaraj", "Force", "VST Shakti",
            
            # Road & Paving
            "Wirtgen", "Vogele", "Hamm", "Bomag", "Dynapac", "Ammann", "LeeBoy",
            
            # Lifting
            "Manitowoc", "Liebherr Cranes", "Palfinger", "Hiab", "Potain", "Zoomlion", "ACE", "TIL",
            
            # Material Handling
            "Toyota Forklifts", "Linde", "Hyster-Yale", "Jungheinrich", "Godrej", "Maini",
            
            # Concrete
            "Schwing Stetter", "Putzmeister", "Ajax Engineering", "KYB Conmat", "Aquarius",
            
            # Mining
            "Metso Outotec", "Sandvik", "Epiroc", "BEML"
        ]
        
        from listings.models import MachineListing
        if MachineListing.objects.exists():
            self.stdout.write(self.style.WARNING('Listings exist. Skipping hard-delete of brands.'))
            if Brand.objects.exists():
                return
        else:
            Brand.all_objects.all().hard_delete()
            
        for b in brands_data:
            Brand.objects.create(
                name=b, 
                slug=slugify(b), 
                is_popular=True
            )
            
        self.stdout.write(self.style.SUCCESS(f'Seeded {Brand.all_objects.count()} brands'))
