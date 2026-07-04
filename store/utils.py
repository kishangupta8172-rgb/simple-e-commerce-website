from decimal import Decimal

from .models import Cart, Product

TAX_RATE = Decimal("0.10")
SHIPPING_FLAT = Decimal("49.00")
FREE_SHIPPING_THRESHOLD = Decimal("999.00")


def get_session_cart(request):
    return request.session.get("cart", {})


def save_session_cart(request, cart_data):
    request.session["cart"] = cart_data
    request.session.modified = True


def sync_db_cart(user, cart_data):
    Cart.objects.filter(user=user).delete()
    for product_id, quantity in cart_data.items():
        if quantity > 0 and Product.objects.filter(pk=product_id).exists():
            Cart.objects.create(user=user, product_id=product_id, quantity=quantity)


def merge_user_cart(user, request):
    session_cart = get_session_cart(request)
    if not session_cart:
        existing = {str(item.product_id): item.quantity for item in Cart.objects.filter(user=user)}
        save_session_cart(request, existing)
        return existing

    db_cart = {str(item.product_id): item.quantity for item in Cart.objects.filter(user=user)}
    for product_id, quantity in db_cart.items():
        session_cart[product_id] = session_cart.get(product_id, 0) + quantity

    save_session_cart(request, session_cart)
    sync_db_cart(user, session_cart)
    return session_cart


def build_cart_items(cart_data):
    items = []
    subtotal = Decimal("0.00")
    cleaned_cart = dict(cart_data)

    for product_id_str, quantity in list(cart_data.items()):
        try:
            product = Product.objects.get(pk=int(product_id_str), is_active=True)
        except Product.DoesNotExist:
            cleaned_cart.pop(product_id_str, None)
            continue

        line_total = product.price * quantity
        subtotal += line_total
        items.append({"product": product, "quantity": quantity, "line_total": line_total})

    tax = subtotal * TAX_RATE
    shipping = Decimal("0.00") if subtotal >= FREE_SHIPPING_THRESHOLD or subtotal == 0 else SHIPPING_FLAT
    grand_total = subtotal + tax + shipping
    return items, subtotal.quantize(Decimal("0.01")), tax.quantize(Decimal("0.01")), shipping.quantize(Decimal("0.01")), grand_total.quantize(Decimal("0.01")), cleaned_cart


def cart_count(cart_data):
    return sum(cart_data.values())
