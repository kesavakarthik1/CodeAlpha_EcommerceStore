"""
Management command: seed_products
Populates the database with sample categories and products.

Usage:
    python manage.py seed_products
    python manage.py seed_products --clear   # wipe existing data first
"""

from django.core.management.base import BaseCommand
from django.utils.text import slugify
from store.models import Category, Product
from decimal import Decimal


CATEGORIES = [
    {'name': 'Electronics',    'description': 'Gadgets, devices, and tech accessories'},
    {'name': 'Clothing',       'description': 'Apparel for all seasons and occasions'},
    {'name': 'Books',          'description': 'Fiction, non-fiction, and educational titles'},
    {'name': 'Home & Kitchen', 'description': 'Furniture, appliances, and kitchenware'},
    {'name': 'Sports',         'description': 'Equipment and gear for every sport'},
    {'name': 'Beauty',         'description': 'Skincare, makeup, and wellness products'},
]

PRODUCTS = [
    # ── Electronics ─────────────────────────────────────────────────────────
    {
        'name': 'Wireless Noise-Cancelling Headphones',
        'category': 'Electronics',
        'description': (
            'Experience studio-quality sound with these premium wireless headphones. '
            'Features active noise cancellation, 30-hour battery life, and ultra-comfortable '
            'ear cups for all-day wear. Bluetooth 5.0 ensures a stable, high-quality connection '
            'up to 30 metres. Foldable design with a carrying case included.'
        ),
        'price': Decimal('89.99'),
        'stock': 45,
    },
    {
        'name': 'Smart Watch Pro X200',
        'category': 'Electronics',
        'description': (
            'Stay connected and track your health with the Smart Watch Pro X200. '
            'Monitors heart rate, SpO₂, sleep quality, and calories burned. '
            'Built-in GPS, water resistance to 50 m, and a crisp AMOLED display. '
            'Compatible with iOS and Android. Battery lasts up to 7 days.'
        ),
        'price': Decimal('149.99'),
        'stock': 30,
    },
    {
        'name': 'Portable Bluetooth Speaker',
        'category': 'Electronics',
        'description': (
            'A rugged, waterproof (IPX7) speaker that delivers powerful 360-degree '
            'sound. Pair two together for true stereo. Up to 24-hour playtime on a '
            'single charge. Built-in microphone for hands-free calls. '
            'Available in four bold colours.'
        ),
        'price': Decimal('49.99'),
        'stock': 60,
    },
    {
        'name': 'USB-C 65W Fast Charger',
        'category': 'Electronics',
        'description': (
            'Charge your laptop, tablet, or phone up to 3× faster than standard chargers. '
            'Universal 65 W GaN technology supports Power Delivery 3.0 and is compatible with '
            'MacBooks, Dell XPS, Samsung, Google Pixel, and more. Compact enough to fit in any bag.'
        ),
        'price': Decimal('29.99'),
        'stock': 120,
    },
    # ── Clothing ─────────────────────────────────────────────────────────────
    {
        'name': 'Men\'s Classic Fit Polo Shirt',
        'category': 'Clothing',
        'description': (
            'A timeless polo crafted from 100 % premium piqué cotton. '
            'Available in 12 colours with a tailored classic fit that suits both casual '
            'and smart-casual occasions. Ribbed collar and cuffs, three-button placket, '
            'and a durable, preshrunk fabric that holds its shape wash after wash.'
        ),
        'price': Decimal('34.99'),
        'stock': 80,
    },
    {
        'name': 'Women\'s Yoga & Running Leggings',
        'category': 'Clothing',
        'description': (
            'High-waisted, four-way stretch leggings made from moisture-wicking '
            'recycled polyester blend. Flatlock seams prevent chafing during high-intensity '
            'workouts. Hidden waistband pocket fits most phones. UPF 50+ sun protection. '
            'Available in sizes XS–3XL.'
        ),
        'price': Decimal('42.99'),
        'stock': 55,
    },
    {
        'name': 'Unisex Hoodie — Heavyweight Fleece',
        'category': 'Clothing',
        'description': (
            'Crafted from 400 gsm brushed fleece for maximum warmth. '
            'Features a kangaroo pocket, adjustable drawstring hood, ribbed cuffs, '
            'and a relaxed oversized fit. Made from 80 % organic cotton / 20 % recycled polyester. '
            'Pre-shrunk and machine washable.'
        ),
        'price': Decimal('59.99'),
        'stock': 40,
    },
    # ── Books ─────────────────────────────────────────────────────────────────
    {
        'name': 'Python Crash Course, 3rd Edition',
        'category': 'Books',
        'description': (
            'A hands-on, project-based introduction to programming for absolute beginners '
            'and experienced programmers alike. Covers Python 3.x fundamentals, data structures, '
            'functions, classes, and concludes with three real-world projects: a game, '
            'data visualisations, and a web application using Django.'
        ),
        'price': Decimal('35.99'),
        'stock': 90,
    },
    {
        'name': 'The Art of Clean Code',
        'category': 'Books',
        'description': (
            'A practical guide to writing elegant, readable, and maintainable software. '
            'Topics include meaningful naming, small functions, error handling, unit testing, '
            'refactoring, and architecture principles. Essential reading for every software '
            'professional who wants to take their craft to the next level.'
        ),
        'price': Decimal('28.99'),
        'stock': 75,
    },
    # ── Home & Kitchen ────────────────────────────────────────────────────────
    {
        'name': 'Stainless Steel Insulated Water Bottle (1 L)',
        'category': 'Home & Kitchen',
        'description': (
            'Double-wall vacuum insulation keeps drinks cold for 24 hours and hot for 12. '
            'Made from food-grade 18/8 stainless steel with no BPA or plastic liner. '
            'Wide-mouth opening fits ice cubes and is dishwasher-safe. '
            'Leak-proof lid with a carry loop. Lifetime manufacturer warranty.'
        ),
        'price': Decimal('24.99'),
        'stock': 100,
    },
    {
        'name': 'Non-Stick Ceramic Cookware Set (5-piece)',
        'category': 'Home & Kitchen',
        'description': (
            'Healthier cooking with zero PTFE/PFOA ceramic non-stick coating. '
            'Set includes: 20 cm frying pan, 24 cm frying pan, 16 cm saucepan, '
            '20 cm saucepan, and a 24 cm stock pot — all with tempered glass lids. '
            'Compatible with gas, electric, ceramic, and induction hobs. '
            'Oven safe to 230 °C.'
        ),
        'price': Decimal('119.99'),
        'stock': 20,
    },
    # ── Sports ───────────────────────────────────────────────────────────────
    {
        'name': 'Adjustable Dumbbell Set (2 × 20 kg)',
        'category': 'Sports',
        'description': (
            'A space-saving pair of adjustable dumbbells that replace 15 sets of weights. '
            'Turn the selector dial to choose from 2, 4, 6, 8, 10, 12, 14, 16, 18, or 20 kg '
            'in seconds. Anti-slip ergonomic handle. Protective tray included. '
            'Ideal for home gyms and compact spaces.'
        ),
        'price': Decimal('199.99'),
        'stock': 15,
    },
    {
        'name': 'Professional Yoga Mat (6 mm, Non-Slip)',
        'category': 'Sports',
        'description': (
            'Eco-friendly TPE foam yoga mat with double-sided non-slip texture for '
            'superior grip in any pose. 183 × 61 cm, 6 mm thick for joint cushioning. '
            'Lightweight (1.2 kg) with alignment guide lines. Includes carry strap. '
            'Easy to clean — simply wipe down after use.'
        ),
        'price': Decimal('39.99'),
        'stock': 65,
    },
    # ── Beauty ────────────────────────────────────────────────────────────────
    {
        'name': 'Vitamin C Brightening Serum (30 ml)',
        'category': 'Beauty',
        'description': (
            'A lightweight, fast-absorbing serum with 20 % stabilised Vitamin C, '
            'hyaluronic acid, and niacinamide. Visibly brightens skin tone, reduces '
            'dark spots, and boosts collagen production. Suitable for all skin types '
            'including sensitive skin. Dermatologist tested, vegan, and cruelty-free. '
            'Apply morning and evening before moisturiser.'
        ),
        'price': Decimal('32.99'),
        'stock': 50,
    },
    {
        'name': 'Natural Argan Oil Hair Mask (250 ml)',
        'category': 'Beauty',
        'description': (
            'An intensive deep-conditioning treatment enriched with pure Moroccan argan oil, '
            'keratin, and vitamin E. Repairs split ends, tames frizz, and restores shine to '
            'dry, damaged, or chemically treated hair. Leave on for 5–10 minutes then rinse. '
            'Suitable for all hair types. Sulphate-free and paraben-free formula.'
        ),
        'price': Decimal('19.99'),
        'stock': 70,
    },
]


class Command(BaseCommand):
    help = 'Seed the database with sample categories and products'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Clear all existing products and categories before seeding',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write(self.style.WARNING('Clearing existing products and categories…'))
            Product.objects.all().delete()
            Category.objects.all().delete()
            self.stdout.write(self.style.SUCCESS('Cleared.'))

        # Create categories
        category_map = {}
        for cat_data in CATEGORIES:
            slug = slugify(cat_data['name'])
            category, created = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    'name':        cat_data['name'],
                    'description': cat_data['description'],
                },
            )
            category_map[cat_data['name']] = category
            status = 'Created' if created else 'Already exists'
            self.stdout.write(f'  Category [{status}]: {category.name}')

        # Create products
        created_count = 0
        skipped_count = 0
        for prod_data in PRODUCTS:
            category = category_map.get(prod_data['category'])
            slug = slugify(prod_data['name'])

            # Ensure slug uniqueness
            base_slug = slug
            counter   = 1
            while Product.objects.filter(slug=slug).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1

            product, created = Product.objects.get_or_create(
                name=prod_data['name'],
                defaults={
                    'slug':        slug,
                    'description': prod_data['description'],
                    'price':       prod_data['price'],
                    'category':    category,
                    'stock':       prod_data['stock'],
                    'available':   True,
                },
            )

            if created:
                created_count += 1
                self.stdout.write(
                    f'  Product [Created]: {product.name} — '
                    f'${product.price} — Stock: {product.stock}'
                )
            else:
                skipped_count += 1
                self.stdout.write(
                    self.style.WARNING(f'  Product [Skipped, already exists]: {product.name}')
                )

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(
            f'Seeding complete: {created_count} product(s) created, '
            f'{skipped_count} skipped.'
        ))
        self.stdout.write(self.style.SUCCESS(
            f'Total products in database: {Product.objects.count()}'
        ))
        self.stdout.write(self.style.SUCCESS(
            f'Total categories in database: {Category.objects.count()}'
        ))
