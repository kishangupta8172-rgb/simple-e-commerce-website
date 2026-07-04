from django.db.models import Sum

from .models import Cart
from .utils import cart_count, get_session_cart


def cart_context(request):
    session_cart = get_session_cart(request)
    count = cart_count(session_cart)

    if request.user.is_authenticated and count == 0:
        count = Cart.objects.filter(user=request.user).aggregate(total=Sum("quantity"))["total"] or 0

    return {"cart_item_count": count}
