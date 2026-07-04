from decimal import Decimal
from io import BytesIO

from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile

from store.models import Category, Product

from PIL import Image, ImageDraw, ImageFont


CATEGORY_COLORS = {
    "Electronics": (37, 99, 235),
    "Fashion": (245, 158, 11),
    "Home & Kitchen": (22, 163, 74),
    "Fitness": (220, 38, 38),
    "high catogories": (15, 118, 110),
    "kddbf": (124, 58, 237),
}


def slugify_filename(value):
    cleaned = "".join(character.lower() if character.isalnum() else "-" for character in value)
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-") or "product"


def blend_color(base, mix, ratio):
    return tuple(int(base[index] * (1 - ratio) + mix[index] * ratio) for index in range(3))


def add_shadow(draw, points, shadow_color):
    shifted = [(x + 12, y + 12) for x, y in points]
    draw.polygon(shifted, fill=shadow_color)


def draw_tshirt(draw, center_x, top_y, scale, fill, outline):
    torso = [
        (center_x - 155 * scale, top_y + 110 * scale),
        (center_x - 245 * scale, top_y + 170 * scale),
        (center_x - 190 * scale, top_y + 250 * scale),
        (center_x - 125 * scale, top_y + 205 * scale),
        (center_x - 125 * scale, top_y + 520 * scale),
        (center_x + 125 * scale, top_y + 520 * scale),
        (center_x + 125 * scale, top_y + 205 * scale),
        (center_x + 190 * scale, top_y + 250 * scale),
        (center_x + 245 * scale, top_y + 170 * scale),
        (center_x + 155 * scale, top_y + 110 * scale),
        (center_x + 95 * scale, top_y + 45 * scale),
        (center_x - 95 * scale, top_y + 45 * scale),
    ]
    draw.polygon(torso, fill=fill, outline=outline)
    draw.rectangle([center_x - 85 * scale, top_y + 40 * scale, center_x + 85 * scale, top_y + 135 * scale], fill=outline)
    draw.polygon([
        (center_x - 95 * scale, top_y + 45 * scale),
        (center_x - 220 * scale, top_y + 160 * scale),
        (center_x - 145 * scale, top_y + 205 * scale),
        (center_x - 55 * scale, top_y + 85 * scale),
    ], fill=fill, outline=outline)
    draw.polygon([
        (center_x + 95 * scale, top_y + 45 * scale),
        (center_x + 220 * scale, top_y + 160 * scale),
        (center_x + 145 * scale, top_y + 205 * scale),
        (center_x + 55 * scale, top_y + 85 * scale),
    ], fill=fill, outline=outline)
    draw.ellipse([center_x - 62 * scale, top_y + 25 * scale, center_x + 62 * scale, top_y + 145 * scale], fill=outline)


def draw_hoodie(draw, center_x, top_y, scale, fill, outline):
    body = [
        (center_x - 175 * scale, top_y + 150 * scale),
        (center_x - 240 * scale, top_y + 220 * scale),
        (center_x - 175 * scale, top_y + 285 * scale),
        (center_x - 120 * scale, top_y + 235 * scale),
        (center_x - 120 * scale, top_y + 540 * scale),
        (center_x + 120 * scale, top_y + 540 * scale),
        (center_x + 120 * scale, top_y + 235 * scale),
        (center_x + 175 * scale, top_y + 285 * scale),
        (center_x + 240 * scale, top_y + 220 * scale),
        (center_x + 175 * scale, top_y + 150 * scale),
        (center_x + 125 * scale, top_y + 75 * scale),
        (center_x - 125 * scale, top_y + 75 * scale),
    ]
    draw.polygon(body, fill=fill, outline=outline)
    draw.ellipse([center_x - 115 * scale, top_y, center_x + 115 * scale, top_y + 205 * scale], fill=outline)
    draw.ellipse([center_x - 78 * scale, top_y + 48 * scale, center_x + 78 * scale, top_y + 175 * scale], fill=fill)
    draw.line([center_x - 50 * scale, top_y + 180 * scale, center_x, top_y + 265 * scale, center_x + 50 * scale, top_y + 180 * scale], fill=outline, width=int(10 * scale))


def draw_jacket(draw, center_x, top_y, scale, fill, outline):
    body = [
        (center_x - 175 * scale, top_y + 155 * scale),
        (center_x - 235 * scale, top_y + 225 * scale),
        (center_x - 185 * scale, top_y + 290 * scale),
        (center_x - 120 * scale, top_y + 245 * scale),
        (center_x - 120 * scale, top_y + 555 * scale),
        (center_x + 120 * scale, top_y + 555 * scale),
        (center_x + 120 * scale, top_y + 245 * scale),
        (center_x + 185 * scale, top_y + 290 * scale),
        (center_x + 235 * scale, top_y + 225 * scale),
        (center_x + 175 * scale, top_y + 155 * scale),
        (center_x + 115 * scale, top_y + 65 * scale),
        (center_x - 115 * scale, top_y + 65 * scale),
    ]
    draw.polygon(body, fill=fill, outline=outline)
    draw.polygon([(center_x - 115 * scale, top_y + 65 * scale), (center_x, top_y + 275 * scale), (center_x + 115 * scale, top_y + 65 * scale)], fill=blend_color(fill, (255, 255, 255), 0.55), outline=outline)
    draw.line([center_x, top_y + 75 * scale, center_x, top_y + 545 * scale], fill=outline, width=int(14 * scale))
    draw.rectangle([center_x - 260 * scale, top_y + 210 * scale, center_x - 170 * scale, top_y + 300 * scale], fill=fill, outline=outline)
    draw.rectangle([center_x + 170 * scale, top_y + 210 * scale, center_x + 260 * scale, top_y + 300 * scale], fill=fill, outline=outline)


def draw_pants(draw, center_x, top_y, scale, fill, outline):
    waist = [
        (center_x - 130 * scale, top_y + 85 * scale),
        (center_x + 130 * scale, top_y + 85 * scale),
        (center_x + 110 * scale, top_y + 190 * scale),
        (center_x - 110 * scale, top_y + 190 * scale),
    ]
    draw.polygon(waist, fill=fill, outline=outline)
    draw.polygon([(center_x - 110 * scale, top_y + 190 * scale), (center_x - 35 * scale, top_y + 190 * scale), (center_x - 75 * scale, top_y + 560 * scale), (center_x - 160 * scale, top_y + 560 * scale)], fill=blend_color(fill, (255, 255, 255), 0.05), outline=outline)
    draw.polygon([(center_x + 35 * scale, top_y + 190 * scale), (center_x + 110 * scale, top_y + 190 * scale), (center_x + 160 * scale, top_y + 560 * scale), (center_x + 75 * scale, top_y + 560 * scale)], fill=blend_color(fill, (0, 0, 0), 0.04), outline=outline)
    draw.line([center_x, top_y + 85 * scale, center_x, top_y + 560 * scale], fill=outline, width=int(12 * scale))


def draw_generic_item(draw, center_x, top_y, scale, fill, outline):
    draw.rounded_rectangle([center_x - 170 * scale, top_y + 110 * scale, center_x + 170 * scale, top_y + 500 * scale], radius=int(48 * scale), fill=fill, outline=outline)
    draw.ellipse([center_x - 90 * scale, top_y + 50 * scale, center_x + 90 * scale, top_y + 220 * scale], fill=blend_color(fill, (255, 255, 255), 0.30), outline=outline)
    draw.rectangle([center_x - 38 * scale, top_y + 220 * scale, center_x + 38 * scale, top_y + 560 * scale], fill=outline)


def draw_product_silhouette(draw, product):
    name = product.name.lower()
    category = product.category.name.lower()
    fill = (245, 247, 250)
    outline = (15, 23, 42)

    if category == "fashion" or any(keyword in name for keyword in ["shirt", "t shirt", "hoodie", "jacket", "kurta"]):
        if "hoodie" in name:
            draw_hoodie(draw, 600, 250, 1.0, fill, outline)
        elif "jacket" in name:
            draw_jacket(draw, 600, 250, 1.0, fill, outline)
        elif any(keyword in name for keyword in ["pant", "chino"]):
            draw_pants(draw, 600, 220, 1.0, fill, outline)
        else:
            draw_tshirt(draw, 600, 240, 1.0, fill, outline)
    else:
        draw_generic_item(draw, 600, 250, 1.0, fill, outline)


def create_product_image(product):
    category_name = product.category.name
    base_color = CATEGORY_COLORS.get(category_name, (37, 99, 235))
    canvas = Image.new("RGB", (1200, 1200), base_color)
    draw = ImageDraw.Draw(canvas)

    for index in range(0, 1200, 120):
        shade = blend_color(base_color, (255, 255, 255), min(index / 1200, 0.35))
        draw.rectangle([index, 0, index + 80, 1200], fill=shade)

    draw.ellipse([70, 80, 360, 370], fill=blend_color(base_color, (255, 255, 255), 0.16))
    draw.ellipse([870, 860, 1145, 1135], fill=blend_color(base_color, (0, 0, 0), 0.18))
    draw.rounded_rectangle([90, 140, 1110, 1060], radius=60, fill=blend_color(base_color, (255, 255, 255), 0.10), outline=blend_color(base_color, (255, 255, 255), 0.18), width=8)

    add_shadow(draw, [(600, 250), (600, 250), (600, 250)], blend_color(base_color, (0, 0, 0), 0.12))
    draw_product_silhouette(draw, product)

    if product.category.name.lower() == "fashion":
        draw.rectangle([260, 880, 940, 940], fill=blend_color(base_color, (255, 255, 255), 0.20), outline=None)
        draw.ellipse([300, 845, 370, 915], fill=blend_color(base_color, (255, 255, 255), 0.35))
        draw.ellipse([830, 845, 900, 915], fill=blend_color(base_color, (255, 255, 255), 0.35))

    image_buffer = BytesIO()
    canvas.save(image_buffer, format="PNG", optimize=True)
    image_buffer.seek(0)

    filename = f"products/generated/{slugify_filename(product.category.name)}-{slugify_filename(product.name)}.png"
    product.image.save(filename, ContentFile(image_buffer.read()), save=False)


class Command(BaseCommand):
    help = "Seed the ShopEase store with additional demo categories and products."

    def handle(self, *args, **options):
        catalog = [
            {
                "category": {
                    "name": "Electronics",
                    "description": "Smart gadgets, accessories, and everyday tech essentials.",
                },
                "products": [
                    {
                        "name": "Wireless Bluetooth Headphones",
                        "description": "Noise-isolating over-ear headphones with deep bass, USB-C charging, and 30-hour battery life.",
                        "price": Decimal("2499.00"),
                        "stock": 24,
                        "rating": Decimal("4.6"),
                        "is_featured": True,
                    },
                    {
                        "name": "Smart Watch Series X",
                        "description": "Fitness tracking smartwatch with heart-rate monitoring, sleep insights, and all-day battery support.",
                        "price": Decimal("3999.00"),
                        "stock": 18,
                        "rating": Decimal("4.4"),
                        "is_featured": True,
                    },
                    {
                        "name": "Portable Bluetooth Speaker",
                        "description": "Compact waterproof speaker with punchy sound and seamless pairing for outdoor use.",
                        "price": Decimal("1799.00"),
                        "stock": 30,
                        "rating": Decimal("4.3"),
                        "is_featured": False,
                    },
                ],
            },
            {
                "category": {
                    "name": "Fashion",
                    "description": "Trendy clothing and wardrobe basics for every season and occasion.",
                },
                "products": [
                    {
                        "name": "Classic Denim Jacket",
                        "description": "Regular-fit denim jacket with sturdy stitching, soft lining, and a timeless casual look.",
                        "price": Decimal("2999.00"),
                        "stock": 16,
                        "rating": Decimal("4.5"),
                        "is_featured": True,
                    },
                    {
                        "name": "Premium Cotton Hoodie",
                        "description": "Soft fleece hoodie with adjustable drawstrings, ribbed cuffs, and a relaxed fit.",
                        "price": Decimal("1599.00"),
                        "stock": 28,
                        "rating": Decimal("4.2"),
                        "is_featured": False,
                    },
                    {
                        "name": "Slim Fit Chino Pants",
                        "description": "Smart-casual chinos made with breathable stretch cotton for all-day comfort.",
                        "price": Decimal("1899.00"),
                        "stock": 22,
                        "rating": Decimal("4.4"),
                        "is_featured": False,
                    },
                ],
            },
            {
                "category": {
                    "name": "Home & Kitchen",
                    "description": "Functional home essentials and kitchen upgrades for daily convenience.",
                },
                "products": [
                    {
                        "name": "Non-Stick Cookware Set",
                        "description": "Three-piece cookware set with easy-clean coating and heat-resistant handles.",
                        "price": Decimal("2899.00"),
                        "stock": 12,
                        "rating": Decimal("4.7"),
                        "is_featured": True,
                    },
                    {
                        "name": "LED Table Lamp",
                        "description": "Minimal desk lamp with adjustable brightness and USB charging support.",
                        "price": Decimal("1299.00"),
                        "stock": 20,
                        "rating": Decimal("4.1"),
                        "is_featured": False,
                    },
                    {
                        "name": "Aroma Diffuser",
                        "description": "Compact diffuser with calm lighting and mist modes for a relaxing room setup.",
                        "price": Decimal("999.00"),
                        "stock": 26,
                        "rating": Decimal("4.0"),
                        "is_featured": False,
                    },
                ],
            },
            {
                "category": {
                    "name": "Fitness",
                    "description": "Workout gear and active essentials for home and outdoor training.",
                },
                "products": [
                    {
                        "name": "Adjustable Dumbbell Pair",
                        "description": "Space-saving dumbbells with secure grip and quick plate adjustment for home workouts.",
                        "price": Decimal("4599.00"),
                        "stock": 10,
                        "rating": Decimal("4.6"),
                        "is_featured": True,
                    },
                    {
                        "name": "Yoga Mat Pro",
                        "description": "Non-slip mat with cushioned support and sweat-resistant surface for daily practice.",
                        "price": Decimal("899.00"),
                        "stock": 35,
                        "rating": Decimal("4.5"),
                        "is_featured": False,
                    },
                ],
            },
        ]

        created_categories = 0
        created_products = 0

        for category_data in catalog:
            category, category_created = Category.objects.get_or_create(
                name=category_data["category"]["name"],
                defaults={"description": category_data["category"]["description"]},
            )
            if category_created:
                created_categories += 1

            if category.description != category_data["category"]["description"]:
                category.description = category_data["category"]["description"]
                category.save(update_fields=["description"])

            for product_data in category_data["products"]:
                product, product_created = Product.objects.get_or_create(
                    name=product_data["name"],
                    category=category,
                    defaults={
                        "description": product_data["description"],
                        "price": product_data["price"],
                        "stock": product_data["stock"],
                        "rating": product_data["rating"],
                        "is_featured": product_data["is_featured"],
                        "is_active": True,
                    },
                )
                if product_created:
                    created_products += 1
                else:
                    updates = []
                    for field in ["description", "price", "stock", "rating", "is_featured"]:
                        value = product_data[field]
                        if getattr(product, field) != value:
                            setattr(product, field, value)
                            updates.append(field)
                    if not product.is_active:
                        product.is_active = True
                        updates.append("is_active")
                    if updates:
                        product.save(update_fields=updates)

                create_product_image(product)
                product.save(update_fields=["image"])

        backfilled_images = 0
        for product in Product.objects.select_related("category").all():
            create_product_image(product)
            product.save(update_fields=["image"])
            backfilled_images += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: {created_categories} categories created, {created_products} products created, {backfilled_images} images backfilled."
        ))