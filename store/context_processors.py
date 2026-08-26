"""
Custom context processors for the store app.
"""


def cart_item_count(request):
    """
    Inject the cart item count into every template context so the
    navigation bar can display the current number of items in the cart.
    """
    cart = request.session.get('cart', {})
    count = sum(item['quantity'] for item in cart.values())
    return {'cart_item_count': count}
