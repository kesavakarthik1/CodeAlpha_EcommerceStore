"""
Views for the CodeAlpha E-commerce Store.

Sections:
  1. Error handlers (404, 500)
  2. Home
  3. Product listing & detail
  4. Cart (session-based)
  5. Checkout & order processing
  6. Order history & detail
  7. Authentication (register, login, logout)
  8. User profile
"""

from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import (
    CheckoutForm,
    ProductSearchForm,
    UserLoginForm,
    UserProfileForm,
    UserRegistrationForm,
)
from .models import Category, Order, OrderItem, Product, UserProfile


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_cart(request):
    """Return the cart dict from the session, creating it if needed."""
    if 'cart' not in request.session:
        request.session['cart'] = {}
    return request.session['cart']


def _save_cart(request, cart):
    """Persist the cart back into the session."""
    request.session['cart'] = cart
    request.session.modified = True


def _cart_summary(cart, products_qs=None):
    """
    Given a raw cart dict {str(product_id): {quantity, price, name, ...}}
    return a list of enriched line-item dicts and the grand total.
    """
    items = []
    total = Decimal('0.00')
    for pid_str, item in cart.items():
        subtotal = Decimal(str(item['price'])) * item['quantity']
        total += subtotal
        items.append({
            'product_id': int(pid_str),
            'name': item['name'],
            'price': Decimal(str(item['price'])),
            'quantity': item['quantity'],
            'subtotal': subtotal,
            'image': item.get('image', ''),
            'slug': item.get('slug', ''),
        })
    return items, total


# ---------------------------------------------------------------------------
# 1. Error handlers
# ---------------------------------------------------------------------------

def handler_404(request, exception=None):
    return render(request, 'store/404.html', status=404)


def handler_500(request):
    return render(request, 'store/500.html', status=500)


# ---------------------------------------------------------------------------
# 2. Home
# ---------------------------------------------------------------------------

def home(request):
    """Homepage — show featured / latest products."""
    featured_products = Product.objects.filter(available=True).order_by('-created_at')[:8]
    categories = Category.objects.all()
    context = {
        'featured_products': featured_products,
        'categories': categories,
    }
    return render(request, 'store/home.html', context)


# ---------------------------------------------------------------------------
# 3. Product listing & detail
# ---------------------------------------------------------------------------

def product_list(request, category_slug=None):
    """
    Display all available products with optional search, category filter,
    and price range filter.
    """
    products = Product.objects.filter(available=True).select_related('category')
    categories = Category.objects.all()
    current_category = None
    form = ProductSearchForm(request.GET or None)

    # Category filter via URL slug
    if category_slug:
        current_category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=current_category)

    # Apply search / price filters from form
    if form.is_valid():
        q = form.cleaned_data.get('q')
        cat_name = form.cleaned_data.get('category')
        min_price = form.cleaned_data.get('min_price')
        max_price = form.cleaned_data.get('max_price')

        if q:
            products = products.filter(name__icontains=q) | products.filter(description__icontains=q)
            products = products.filter(available=True)

        if cat_name and not category_slug:
            products = products.filter(category__name__icontains=cat_name)

        if min_price is not None:
            products = products.filter(price__gte=min_price)

        if max_price is not None:
            products = products.filter(price__lte=max_price)

    products = products.distinct().order_by('name')

    context = {
        'products': products,
        'categories': categories,
        'current_category': current_category,
        'form': form,
        'search_query': request.GET.get('q', ''),
    }
    return render(request, 'store/products.html', context)


def product_detail(request, slug):
    """Show full details of a single product."""
    product = get_object_or_404(Product, slug=slug, available=True)
    related_products = Product.objects.filter(
        category=product.category, available=True
    ).exclude(pk=product.pk)[:4]

    context = {
        'product': product,
        'related_products': related_products,
    }
    return render(request, 'store/product_detail.html', context)


# ---------------------------------------------------------------------------
# 4. Cart (session-based)
# ---------------------------------------------------------------------------

def cart_detail(request):
    """Display the shopping cart."""
    cart = _get_cart(request)
    items, total = _cart_summary(cart)
    context = {
        'cart_items': items,
        'cart_total': total,
    }
    return render(request, 'store/cart.html', context)


@require_POST
def cart_add(request, product_id):
    """
    Add a product to the cart or increase its quantity.
    Returns JSON when the request is AJAX, otherwise redirects.
    """
    product = get_object_or_404(Product, pk=product_id, available=True)
    cart = _get_cart(request)
    pid = str(product_id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    # Validate against stock
    current_qty = cart[pid]['quantity'] if pid in cart else 0
    new_qty = current_qty + quantity

    if product.stock == 0:
        msg = f'"{product.name}" is out of stock.'
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': msg}, status=400)
        messages.error(request, msg)
        return redirect('store:product_detail', slug=product.slug)

    if new_qty > product.stock:
        new_qty = product.stock
        msg = f'Only {product.stock} unit(s) of "{product.name}" available. Quantity adjusted.'
        messages.warning(request, msg)

    cart[pid] = {
        'quantity': new_qty,
        'price': str(product.price),
        'name': product.name,
        'image': product.image_url,
        'slug': product.slug,
    }
    _save_cart(request, cart)

    cart_count = sum(i['quantity'] for i in cart.values())
    success_msg = f'"{product.name}" added to your cart.'

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'message': success_msg,
            'cart_count': cart_count,
        })

    messages.success(request, success_msg)
    next_url = request.POST.get('next', '')
    if next_url:
        return redirect(next_url)
    return redirect('store:cart_detail')


@require_POST
def cart_remove(request, product_id):
    """Remove a product from the cart entirely."""
    cart = _get_cart(request)
    pid = str(product_id)

    if pid in cart:
        removed_name = cart[pid]['name']
        del cart[pid]
        _save_cart(request, cart)
        msg = f'"{removed_name}" removed from your cart.'
    else:
        msg = 'Item not found in cart.'

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        cart_items, cart_total = _cart_summary(cart)
        return JsonResponse({
            'success': True,
            'message': msg,
            'cart_count': sum(i['quantity'] for i in cart.values()),
            'cart_total': str(cart_total),
        })

    messages.success(request, msg)
    return redirect('store:cart_detail')


@require_POST
def cart_update(request, product_id):
    """Update the quantity of a product already in the cart."""
    product = get_object_or_404(Product, pk=product_id)
    cart = _get_cart(request)
    pid = str(product_id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    if pid not in cart:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'success': False, 'message': 'Item not in cart.'}, status=400)
        messages.error(request, 'Item not found in cart.')
        return redirect('store:cart_detail')

    if quantity <= 0:
        # Treat zero/negative quantity as a remove
        del cart[pid]
        _save_cart(request, cart)
        msg = f'"{product.name}" removed from your cart.'
    else:
        if quantity > product.stock:
            quantity = product.stock
            msg = f'Quantity adjusted to available stock ({product.stock}).'
            messages.warning(request, msg)
        else:
            msg = 'Cart updated.'
        cart[pid]['quantity'] = quantity
        _save_cart(request, cart)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        cart_items, cart_total = _cart_summary(cart)
        pid_item = cart.get(pid)
        item_subtotal = (
            Decimal(str(pid_item['price'])) * pid_item['quantity']
            if pid_item else Decimal('0.00')
        )
        return JsonResponse({
            'success': True,
            'message': msg,
            'cart_count': sum(i['quantity'] for i in cart.values()),
            'cart_total': str(cart_total),
            'item_subtotal': str(item_subtotal),
            'item_quantity': cart[pid]['quantity'] if pid in cart else 0,
        })

    messages.success(request, msg)
    return redirect('store:cart_detail')


@require_POST
def cart_clear(request):
    """Clear all items from the cart."""
    request.session['cart'] = {}
    request.session.modified = True
    messages.success(request, 'Your cart has been cleared.')
    return redirect('store:cart_detail')


# ---------------------------------------------------------------------------
# 5. Checkout & order processing
# ---------------------------------------------------------------------------

@login_required
def checkout(request):
    """
    GET  — Show checkout form with cart summary.
    POST — Validate form, verify stock server-side, create Order + OrderItems,
           reduce stock, clear cart, redirect to success page.
    """
    cart = _get_cart(request)

    if not cart:
        messages.warning(request, 'Your cart is empty. Add some products before checking out.')
        return redirect('store:product_list')

    # Pre-fill form with profile data if available
    initial = {}
    try:
        profile = request.user.profile
        initial = {
            'full_name': f'{request.user.first_name} {request.user.last_name}'.strip()
                         or request.user.username,
            'phone':       profile.phone,
            'address':     profile.address,
            'city':        profile.city,
            'state':       profile.state,
            'postal_code': profile.postal_code,
            'country':     profile.country,
        }
    except UserProfile.DoesNotExist:
        pass

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # ----------------------------------------------------------------
            # Server-side order processing — never trust client prices/totals
            # ----------------------------------------------------------------
            errors = []
            order_lines = []   # list of (product, quantity, current_price)

            for pid_str, cart_item in cart.items():
                try:
                    product = Product.objects.select_for_update().get(
                        pk=int(pid_str), available=True
                    )
                except Product.DoesNotExist:
                    errors.append(
                        f'Product "{cart_item["name"]}" is no longer available.'
                    )
                    continue

                qty = cart_item['quantity']

                if product.stock < qty:
                    errors.append(
                        f'Only {product.stock} unit(s) of "{product.name}" left in stock '
                        f'(you requested {qty}). Please update your cart.'
                    )
                    continue

                order_lines.append((product, qty, product.price))

            if errors:
                for err in errors:
                    messages.error(request, err)
                cart_items, cart_total = _cart_summary(cart)
                return render(request, 'store/checkout.html', {
                    'form': form,
                    'cart_items': cart_items,
                    'cart_total': cart_total,
                })

            # Calculate total server-side
            server_total = sum(price * qty for _, qty, price in order_lines)

            try:
                with transaction.atomic():
                    order = Order.objects.create(
                        user=request.user,
                        total_amount=server_total,
                        shipping_full_name=form.cleaned_data['full_name'],
                        shipping_address=form.cleaned_data['address'],
                        shipping_city=form.cleaned_data['city'],
                        shipping_state=form.cleaned_data['state'],
                        shipping_postal_code=form.cleaned_data['postal_code'],
                        shipping_country=form.cleaned_data['country'],
                        shipping_phone=form.cleaned_data['phone'],
                        status=Order.STATUS_PENDING,
                    )

                    for product, qty, price in order_lines:
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            quantity=qty,
                            price=price,
                        )
                        # Reduce stock
                        product.stock -= qty
                        if product.stock == 0:
                            product.available = False
                        product.save(update_fields=['stock', 'available'])

                    # Clear the cart
                    request.session['cart'] = {}
                    request.session.modified = True

            except Exception:
                messages.error(
                    request,
                    'An error occurred while processing your order. Please try again.'
                )
                cart_items, cart_total = _cart_summary(cart)
                return render(request, 'store/checkout.html', {
                    'form': form,
                    'cart_items': cart_items,
                    'cart_total': cart_total,
                })

            messages.success(request, f'Order #{order.pk} placed successfully!')
            return redirect('store:order_success', order_id=order.pk)

    else:
        form = CheckoutForm(initial=initial)

    cart_items, cart_total = _cart_summary(cart)
    context = {
        'form': form,
        'cart_items': cart_items,
        'cart_total': cart_total,
    }
    return render(request, 'store/checkout.html', context)


@login_required
def order_success(request, order_id):
    """Confirmation page shown after a successful order placement."""
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, 'store/order_success.html', {'order': order})


# ---------------------------------------------------------------------------
# 6. Order history & detail
# ---------------------------------------------------------------------------

@login_required
def order_list(request):
    """Show all orders belonging to the currently logged-in user."""
    orders = Order.objects.filter(user=request.user).prefetch_related('items').order_by('-created_at')
    return render(request, 'store/orders.html', {'orders': orders})


@login_required
def order_detail(request, order_id):
    """
    Show the details of a single order.
    Strict user isolation: 404 if the order belongs to another user.
    """
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})


# ---------------------------------------------------------------------------
# 7. Authentication
# ---------------------------------------------------------------------------

def register_view(request):
    """User registration."""
    if request.user.is_authenticated:
        return redirect('store:home')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f'Welcome, {user.first_name or user.username}! Your account has been created.'
            )
            return redirect('store:home')
    else:
        form = UserRegistrationForm()

    return render(request, 'store/register.html', {'form': form})


def login_view(request):
    """User login."""
    if request.user.is_authenticated:
        return redirect('store:home')

    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            next_url = request.GET.get('next', '')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('store:home')
        else:
            messages.error(request, 'Invalid username or password. Please try again.')
    else:
        form = UserLoginForm(request)

    return render(request, 'store/login.html', {'form': form})


@login_required
def logout_view(request):
    """User logout — POST only for CSRF safety."""
    if request.method == 'POST':
        logout(request)
        messages.success(request, 'You have been logged out successfully.')
        return redirect('store:home')
    return render(request, 'store/logout_confirm.html')


# ---------------------------------------------------------------------------
# 8. User profile
# ---------------------------------------------------------------------------

@login_required
def profile_view(request):
    """Display and update the user's profile."""
    try:
        profile = request.user.profile
    except UserProfile.DoesNotExist:
        profile = UserProfile.objects.create(user=request.user)

    if request.method == 'POST':
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            # Update User model fields
            request.user.first_name = form.cleaned_data.get('first_name', request.user.first_name)
            request.user.last_name  = form.cleaned_data.get('last_name',  request.user.last_name)
            request.user.email      = form.cleaned_data.get('email',      request.user.email)
            request.user.save(update_fields=['first_name', 'last_name', 'email'])
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('store:profile')
    else:
        form = UserProfileForm(
            instance=profile,
            initial={
                'first_name': request.user.first_name,
                'last_name':  request.user.last_name,
                'email':      request.user.email,
            }
        )

    recent_orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    context = {
        'form': form,
        'profile': profile,
        'recent_orders': recent_orders,
    }
    return render(request, 'store/profile.html', context)
