from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AddressForm, CheckoutForm, ContactForm, LoginForm, ProfileForm, RegistrationForm, ReviewForm
from .models import Cart, Category, ContactMessage, NewsletterSubscriber, Order, OrderItem, Product, Review, ShippingAddress, WishlistItem
from .utils import build_cart_items, get_session_cart, merge_user_cart, save_session_cart, sync_db_cart


def home(request):
    featured_products = Product.objects.filter(is_active=True, is_featured=True).select_related("category")[:8]
    latest_products = Product.objects.filter(is_active=True).select_related("category")[:8]
    categories = Category.objects.filter(is_active=True).annotate(product_count=Count("products"))[:6]
    reviews = Review.objects.filter(is_approved=True).select_related("user", "product")[:3]
    stats = {
        "products": Product.objects.filter(is_active=True).count(),
        "categories": Category.objects.filter(is_active=True).count(),
        "orders": Order.objects.count(),
    }
    return render(
        request,
        "home.html",
        {
            "featured_products": featured_products,
            "latest_products": latest_products,
            "categories": categories,
            "reviews": reviews,
            "stats": stats,
        },
    )


def products_list(request):
    queryset = Product.objects.filter(is_active=True).select_related("category")
    search_query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    sort_value = request.GET.get("sort", "latest")

    if search_query:
        queryset = queryset.filter(name__icontains=search_query) | queryset.filter(description__icontains=search_query)
    if category_id:
        queryset = queryset.filter(category_id=category_id)
    if sort_value == "price_low":
        queryset = queryset.order_by("price")
    elif sort_value == "price_high":
        queryset = queryset.order_by("-price")
    elif sort_value == "rating":
        queryset = queryset.order_by("-rating", "-created_at")
    else:
        queryset = queryset.order_by("-created_at")

    paginator = Paginator(queryset.distinct(), 12)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "products.html",
        {
            "page_obj": page_obj,
            "categories": Category.objects.filter(is_active=True),
            "search_query": search_query,
            "category_id": category_id,
            "sort_value": sort_value,
        },
    )


def product_detail(request, pk):
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk, is_active=True)
    images = product.images.all()
    reviews = product.reviews.filter(is_approved=True).select_related("user")
    related_products = Product.objects.filter(category=product.category, is_active=True).exclude(pk=product.pk)[:4]
    review_form = ReviewForm()

    if request.method == "POST" and request.user.is_authenticated:
        review_form = ReviewForm(request.POST)
        if review_form.is_valid():
            review = review_form.save(commit=False)
            review.product = product
            review.user = request.user
            review.save()
            messages.success(request, "Your review was submitted successfully.")
            return redirect(product.get_absolute_url())

    user_wishlist = WishlistItem.objects.filter(user=request.user, product=product).exists() if request.user.is_authenticated else False
    return render(
        request,
        "product_detail.html",
        {
            "product": product,
            "images": images,
            "reviews": reviews,
            "related_products": related_products,
            "review_form": review_form,
            "user_wishlist": user_wishlist,
        },
    )


@require_POST
def add_to_cart(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    quantity = max(1, int(request.POST.get("quantity", 1)))
    cart_data = get_session_cart(request)
    product_key = str(product.pk)
    cart_data[product_key] = cart_data.get(product_key, 0) + quantity
    save_session_cart(request, cart_data)
    if request.user.is_authenticated:
        sync_db_cart(request.user, cart_data)
    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        return JsonResponse({"status": "success", "cart_count": sum(cart_data.values()), "message": f"{product.name} added to cart."})
    messages.success(request, f"{product.name} added to cart.")
    return redirect("cart")


@require_POST
def update_cart(request, pk):
    quantity = int(request.POST.get("quantity", 1))
    cart_data = get_session_cart(request)
    key = str(pk)
    if quantity <= 0:
        cart_data.pop(key, None)
    else:
        cart_data[key] = quantity
    save_session_cart(request, cart_data)
    if request.user.is_authenticated:
        sync_db_cart(request.user, cart_data)
    return redirect("cart")


@require_POST
def remove_from_cart(request, pk):
    cart_data = get_session_cart(request)
    cart_data.pop(str(pk), None)
    save_session_cart(request, cart_data)
    if request.user.is_authenticated:
        sync_db_cart(request.user, cart_data)
    messages.success(request, "Item removed from cart.")
    return redirect("cart")


def cart_view(request):
    if request.user.is_authenticated:
        merge_user_cart(request.user, request)
    cart_data = get_session_cart(request)
    items, subtotal, tax, shipping, grand_total, cleaned_cart = build_cart_items(cart_data)
    if cleaned_cart != cart_data:
        save_session_cart(request, cleaned_cart)
        if request.user.is_authenticated:
            sync_db_cart(request.user, cleaned_cart)

    return render(
        request,
        "cart.html",
        {
            "items": items,
            "subtotal": subtotal,
            "tax": tax,
            "shipping": shipping,
            "grand_total": grand_total,
        },
    )


@login_required
def checkout(request):
    if request.user.is_authenticated:
        merge_user_cart(request.user, request)
    cart_data = get_session_cart(request)
    items, subtotal, tax, shipping, grand_total, cleaned_cart = build_cart_items(cart_data)
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("cart")

    initial = {
        "full_name": request.user.full_name,
        "email": request.user.email,
    }
    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            data = form.cleaned_data
            order = Order.objects.create(
                user=request.user,
                full_name=data["full_name"],
                email=data["email"],
                phone=data["phone"],
                shipping_address=data["shipping_address"],
                city=data["city"],
                state=data["state"],
                postal_code=data["postal_code"],
                country=data["country"],
                payment_method=data["payment_method"],
                notes=data["notes"],
                subtotal=subtotal,
                tax_amount=tax,
                shipping_cost=shipping,
                total_amount=grand_total,
            )
            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item["product"],
                    quantity=item["quantity"],
                    price=item["product"].price,
                )
            if data.get("save_address"):
                ShippingAddress.objects.create(
                    user=request.user,
                    label="Checkout Address",
                    full_name=data["full_name"],
                    phone=data["phone"],
                    address_line1=data["shipping_address"],
                    city=data["city"],
                    state=data["state"],
                    postal_code=data["postal_code"],
                    country=data["country"],
                    is_default=True,
                )
            save_session_cart(request, {})
            sync_db_cart(request.user, {})
            messages.success(request, "Order placed successfully.")
            return redirect("order_confirmation", order_id=order.id)
    else:
        form = CheckoutForm(initial=initial)

    return render(
        request,
        "checkout.html",
        {
            "form": form,
            "items": items,
            "subtotal": subtotal,
            "tax": tax,
            "shipping": shipping,
            "grand_total": grand_total,
        },
    )


@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items__product"), pk=order_id, user=request.user)
    return render(request, "order_confirmation.html", {"order": order})


@login_required
def dashboard(request):
    profile_form = ProfileForm(instance=request.user)
    address_form = AddressForm()
    if request.method == "POST":
        form_type = request.POST.get("form_type")
        if form_type == "profile":
            profile_form = ProfileForm(request.POST, instance=request.user)
            if profile_form.is_valid():
                profile_form.save()
                messages.success(request, "Profile updated successfully.")
                return redirect("dashboard")
        elif form_type == "address":
            address_form = AddressForm(request.POST)
            if address_form.is_valid():
                address = address_form.save(commit=False)
                address.user = request.user
                if address.is_default:
                    ShippingAddress.objects.filter(user=request.user).update(is_default=False)
                address.save()
                messages.success(request, "Address saved successfully.")
                return redirect("dashboard")

    orders = request.user.orders.prefetch_related("items__product")
    addresses = request.user.shipping_addresses.all()
    wishlist = WishlistItem.objects.filter(user=request.user).select_related("product", "product__category")
    return render(
        request,
        "dashboard.html",
        {
            "profile_form": profile_form,
            "address_form": address_form,
            "orders": orders,
            "addresses": addresses,
            "wishlist": wishlist,
        },
    )


@user_passes_test(lambda user: user.is_staff, login_url="login")
def admin_dashboard(request):
    stats = {
        "products": Product.objects.count(),
        "users": request.user.__class__.objects.count(),
        "orders": Order.objects.count(),
        "revenue": Order.objects.aggregate(total=Sum("total_amount"))["total"] or Decimal("0.00"),
        "pending": Order.objects.filter(status=Order.Status.PENDING).count(),
        "processing": Order.objects.filter(status=Order.Status.PROCESSING).count(),
        "shipped": Order.objects.filter(status=Order.Status.SHIPPED).count(),
        "delivered": Order.objects.filter(status=Order.Status.DELIVERED).count(),
    }
    recent_orders = Order.objects.prefetch_related("items__product")[:8]
    low_stock_products = Product.objects.filter(stock__lte=10, is_active=True)[:8]
    return render(
        request,
        "admin_dashboard.html",
        {
            "stats": stats,
            "recent_orders": recent_orders,
            "low_stock_products": low_stock_products,
        },
    )


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.cleaned_data["user"]
        login(request, user)
        merge_user_cart(user, request)
        messages.success(request, "Welcome back!")
        return redirect("dashboard")
    return render(request, "login.html", {"form": form})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.full_name = form.cleaned_data["full_name"]
        user.email = form.cleaned_data["email"]
        user.save()
        login(request, user)
        messages.success(request, "Account created successfully.")
        return redirect("dashboard")
    return render(request, "register.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect("home")


def about(request):
    return render(request, "about.html")


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Your message was sent successfully.")
        return redirect("contact")
    return render(request, "contact.html", {"form": form})


@require_POST
def newsletter_subscribe(request):
    email = request.POST.get("email", "").strip().lower()
    if email:
        NewsletterSubscriber.objects.get_or_create(email=email)
        messages.success(request, "Subscribed to newsletter.")
    return redirect(request.META.get("HTTP_REFERER", "home"))


@login_required
@require_POST
def toggle_wishlist(request, pk):
    product = get_object_or_404(Product, pk=pk, is_active=True)
    wishlist_item = WishlistItem.objects.filter(user=request.user, product=product)
    if wishlist_item.exists():
        wishlist_item.delete()
        messages.info(request, "Removed from wishlist.")
    else:
        WishlistItem.objects.create(user=request.user, product=product)
        messages.success(request, "Added to wishlist.")
    return redirect(request.META.get("HTTP_REFERER", product.get_absolute_url()))
