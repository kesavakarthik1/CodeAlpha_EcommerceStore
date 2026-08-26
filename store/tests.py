"""
Tests for the CodeAlpha E-commerce Store.

Test sections:
  1.  Model tests          — Product, Order, OrderItem, Category, UserProfile
  2.  Product listing      — view, search, category filter
  3.  Product detail       — valid product, 404, out-of-stock
  4.  Authentication       — register, login, logout
  5.  Cart                 — add, remove, update, clear, stock validation
  6.  Checkout             — auth guard, empty cart, order creation, stock reduction
  7.  Order history        — list, detail, user isolation
  8.  Order total          — server-side calculation
  9.  Profile              — view, update
"""

from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse

from .models import Category, Order, OrderItem, Product, UserProfile


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_category(name='Electronics', slug=None):
    slug = slug or name.lower().replace(' ', '-')
    return Category.objects.create(name=name, slug=slug)


def make_product(name='Test Product', price='19.99', stock=10,
                 category=None, available=True, slug=None):
    slug = slug or name.lower().replace(' ', '-')
    return Product.objects.create(
        name=name,
        slug=slug,
        description='A test product description.',
        price=Decimal(price),
        stock=stock,
        available=available,
        category=category,
    )


def make_user(username='testuser', password='testpass123'):
    return User.objects.create_user(username=username, password=password,
                                    email=f'{username}@example.com')


# ===========================================================================
# 1. Model Tests
# ===========================================================================

class CategoryModelTest(TestCase):
    def test_str(self):
        cat = make_category('Books')
        self.assertEqual(str(cat), 'Books')

    def test_get_absolute_url(self):
        cat = make_category('Books', 'books')
        url = cat.get_absolute_url()
        self.assertIn('books', url)


class ProductModelTest(TestCase):
    def setUp(self):
        self.cat = make_category()
        self.product = make_product(category=self.cat)

    def test_str(self):
        self.assertEqual(str(self.product), 'Test Product')

    def test_is_in_stock_true(self):
        self.assertTrue(self.product.is_in_stock)

    def test_is_in_stock_false_when_stock_zero(self):
        self.product.stock = 0
        self.product.save()
        self.assertFalse(self.product.is_in_stock)

    def test_is_in_stock_false_when_not_available(self):
        self.product.available = False
        self.product.save()
        self.assertFalse(self.product.is_in_stock)

    def test_get_absolute_url(self):
        url = self.product.get_absolute_url()
        self.assertIn(self.product.slug, url)

    def test_image_url_empty_when_no_image(self):
        self.assertEqual(self.product.image_url, '')


class OrderItemModelTest(TestCase):
    def setUp(self):
        self.user    = make_user()
        self.product = make_product()
        self.order   = Order.objects.create(
            user=self.user,
            total_amount=Decimal('0.00'),
            shipping_full_name='Test User',
            shipping_address='123 Test St',
            shipping_city='Testville',
            shipping_state='TS',
            shipping_postal_code='12345',
            shipping_country='Testland',
            shipping_phone='555-0100',
        )

    def test_order_item_subtotal(self):
        item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name=self.product.name,
            quantity=3,
            price=Decimal('10.00'),
        )
        self.assertEqual(item.get_subtotal(), Decimal('30.00'))

    def test_order_item_str(self):
        item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            product_name='Test Product',
            quantity=2,
            price=Decimal('5.00'),
        )
        self.assertIn('Test Product', str(item))
        self.assertIn('2', str(item))

    def test_order_calculate_total(self):
        OrderItem.objects.create(
            order=self.order, product=self.product,
            product_name='Test Product', quantity=2, price=Decimal('15.00'),
        )
        OrderItem.objects.create(
            order=self.order, product=self.product,
            product_name='Test Product', quantity=1, price=Decimal('10.00'),
        )
        total = self.order.calculate_total()
        self.assertEqual(total, Decimal('40.00'))


class UserProfileSignalTest(TestCase):
    def test_profile_created_on_user_creation(self):
        user = make_user('signaluser')
        self.assertTrue(UserProfile.objects.filter(user=user).exists())


# ===========================================================================
# 2. Product Listing
# ===========================================================================

class ProductListViewTest(TestCase):
    def setUp(self):
        self.client  = Client()
        self.cat     = make_category('Electronics', 'electronics')
        self.product = make_product('Laptop', '999.99', stock=5, category=self.cat)
        self.url     = reverse('store:product_list')

    def test_product_list_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Laptop')

    def test_product_list_uses_correct_template(self):
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'store/products.html')

    def test_product_search(self):
        make_product('Camera', '299.99', stock=3, category=self.cat, slug='camera')
        response = self.client.get(self.url, {'q': 'Camera'})
        self.assertContains(response, 'Camera')
        self.assertNotContains(response, 'Laptop')

    def test_product_category_filter(self):
        sports = make_category('Sports', 'sports')
        make_product('Football', '19.99', stock=20, category=sports, slug='football')
        url = reverse('store:products_by_category', kwargs={'category_slug': 'sports'})
        response = self.client.get(url)
        self.assertContains(response, 'Football')
        self.assertNotContains(response, 'Laptop')

    def test_out_of_stock_product_still_listed(self):
        make_product('Old Item', '5.00', stock=0, category=self.cat,
                     available=True, slug='old-item')
        response = self.client.get(self.url)
        self.assertContains(response, 'Old Item')

    def test_unavailable_product_not_listed(self):
        make_product('Hidden Item', '5.00', stock=10, category=self.cat,
                     available=False, slug='hidden-item')
        response = self.client.get(self.url)
        self.assertNotContains(response, 'Hidden Item')

    def test_empty_product_list_shows_empty_state(self):
        Product.objects.all().delete()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No products found')

    def test_price_filter(self):
        make_product('Cheap Item', '5.00', stock=10, category=self.cat, slug='cheap')
        response = self.client.get(self.url, {'min_price': '100', 'max_price': '2000'})
        self.assertContains(response, 'Laptop')
        self.assertNotContains(response, 'Cheap Item')


# ===========================================================================
# 3. Product Detail
# ===========================================================================

class ProductDetailViewTest(TestCase):
    def setUp(self):
        self.client  = Client()
        self.cat     = make_category()
        self.product = make_product(category=self.cat)
        self.url     = reverse('store:product_detail', kwargs={'slug': self.product.slug})

    def test_product_detail_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_product_detail_uses_correct_template(self):
        response = self.client.get(self.url)
        self.assertTemplateUsed(response, 'store/product_detail.html')

    def test_product_detail_shows_product_info(self):
        response = self.client.get(self.url)
        self.assertContains(response, self.product.name)
        self.assertContains(response, str(self.product.price))

    def test_product_detail_404_for_invalid_slug(self):
        url      = reverse('store:product_detail', kwargs={'slug': 'does-not-exist'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_product_detail_404_for_unavailable(self):
        self.product.available = False
        self.product.save()
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 404)

    def test_out_of_stock_product_has_no_add_to_cart_button(self):
        self.product.stock = 0
        self.product.save()
        response = self.client.get(self.url)
        self.assertContains(response, 'Out of Stock')
        self.assertNotContains(response, 'Add to Cart')


# ===========================================================================
# 4. Authentication
# ===========================================================================

class RegistrationTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url    = reverse('store:register')

    def test_register_page_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_register_creates_user(self):
        response = self.client.post(self.url, {
            'first_name': 'Test',
            'last_name':  'User',
            'username':   'newuser',
            'email':      'newuser@example.com',
            'password1':  'Securepass1!',
            'password2':  'Securepass1!',
        })
        self.assertEqual(User.objects.filter(username='newuser').count(), 1)

    def test_register_logs_user_in(self):
        self.client.post(self.url, {
            'first_name': 'Test',
            'last_name':  'User',
            'username':   'newuser2',
            'email':      'newuser2@example.com',
            'password1':  'Securepass1!',
            'password2':  'Securepass1!',
        })
        response = self.client.get(reverse('store:home'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_register_duplicate_username_fails(self):
        make_user('existinguser')
        response = self.client.post(self.url, {
            'first_name': 'Test',
            'last_name':  'User',
            'username':   'existinguser',
            'email':      'other@example.com',
            'password1':  'Securepass1!',
            'password2':  'Securepass1!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.filter(username='existinguser').count(), 1)

    def test_register_password_mismatch_fails(self):
        response = self.client.post(self.url, {
            'first_name': 'Test',
            'last_name':  'User',
            'username':   'mismatchuser',
            'email':      'mismatch@example.com',
            'password1':  'Securepass1!',
            'password2':  'DifferentPass1!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='mismatchuser').exists())

    def test_register_redirects_authenticated_user(self):
        user = make_user()
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('store:home'))


class LoginTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user   = make_user()
        self.url    = reverse('store:login')

    def test_login_page_200(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_valid_login_redirects(self):
        response = self.client.post(self.url, {
            'username': 'testuser',
            'password': 'testpass123',
        })
        self.assertRedirects(response, reverse('store:home'))

    def test_valid_login_authenticates_user(self):
        self.client.post(self.url, {'username': 'testuser', 'password': 'testpass123'})
        response = self.client.get(reverse('store:home'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_invalid_login_fails(self):
        response = self.client.post(self.url, {
            'username': 'testuser',
            'password': 'wrongpassword',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.wsgi_request.user.is_authenticated)

    def test_login_redirects_already_authenticated(self):
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('store:home'))


class LogoutTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user   = make_user()
        self.client.login(username='testuser', password='testpass123')

    def test_logout_post_redirects(self):
        response = self.client.post(reverse('store:logout'))
        self.assertRedirects(response, reverse('store:home'))

    def test_logout_logs_out_user(self):
        self.client.post(reverse('store:logout'))
        response = self.client.get(reverse('store:home'))
        self.assertFalse(response.wsgi_request.user.is_authenticated)


# ===========================================================================
# 5. Cart
# ===========================================================================

class CartTest(TestCase):
    def setUp(self):
        self.client  = Client()
        self.product = make_product(stock=10)
        self.cart_url   = reverse('store:cart_detail')
        self.add_url    = reverse('store:cart_add',    kwargs={'product_id': self.product.pk})
        self.remove_url = reverse('store:cart_remove', kwargs={'product_id': self.product.pk})
        self.update_url = reverse('store:cart_update', kwargs={'product_id': self.product.pk})
        self.clear_url  = reverse('store:cart_clear')

    def test_cart_page_200(self):
        response = self.client.get(self.cart_url)
        self.assertEqual(response.status_code, 200)

    def test_add_product_to_cart(self):
        response = self.client.post(self.add_url, {'quantity': '2'})
        self.assertIn('cart', self.client.session)
        cart = self.client.session['cart']
        self.assertIn(str(self.product.pk), cart)
        self.assertEqual(cart[str(self.product.pk)]['quantity'], 2)

    def test_add_product_redirects(self):
        response = self.client.post(self.add_url, {'quantity': '1'})
        self.assertRedirects(response, self.cart_url)

    def test_cart_shows_added_product(self):
        self.client.post(self.add_url, {'quantity': '1'})
        response = self.client.get(self.cart_url)
        self.assertContains(response, self.product.name)

    def test_remove_product_from_cart(self):
        self.client.post(self.add_url, {'quantity': '1'})
        self.client.post(self.remove_url)
        cart = self.client.session.get('cart', {})
        self.assertNotIn(str(self.product.pk), cart)

    def test_update_cart_quantity(self):
        self.client.post(self.add_url, {'quantity': '1'})
        self.client.post(self.update_url, {'quantity': '5'})
        cart = self.client.session['cart']
        self.assertEqual(cart[str(self.product.pk)]['quantity'], 5)

    def test_update_quantity_to_zero_removes_item(self):
        self.client.post(self.add_url, {'quantity': '1'})
        self.client.post(self.update_url, {'quantity': '0'})
        cart = self.client.session.get('cart', {})
        self.assertNotIn(str(self.product.pk), cart)

    def test_clear_cart(self):
        self.client.post(self.add_url, {'quantity': '1'})
        self.client.post(self.clear_url)
        cart = self.client.session.get('cart', {})
        self.assertEqual(cart, {})

    def test_add_out_of_stock_product_fails(self):
        self.product.stock = 0
        self.product.save()
        self.client.post(self.add_url, {'quantity': '1'})
        cart = self.client.session.get('cart', {})
        self.assertNotIn(str(self.product.pk), cart)

    def test_cart_quantity_capped_at_stock(self):
        self.client.post(self.add_url, {'quantity': '100'})
        cart = self.client.session['cart']
        self.assertLessEqual(cart[str(self.product.pk)]['quantity'], self.product.stock)

    def test_cart_persists_across_requests(self):
        self.client.post(self.add_url, {'quantity': '3'})
        # Navigate to another page
        self.client.get(reverse('store:product_list'))
        cart = self.client.session.get('cart', {})
        self.assertIn(str(self.product.pk), cart)
        self.assertEqual(cart[str(self.product.pk)]['quantity'], 3)

    def test_empty_cart_shows_empty_state(self):
        response = self.client.get(self.cart_url)
        self.assertContains(response, 'Your cart is empty')


# ===========================================================================
# 6. Checkout & Order Processing
# ===========================================================================

VALID_SHIPPING = {
    'full_name':   'Jane Smith',
    'address':     '456 Oak Avenue',
    'city':        'Springfield',
    'state':       'IL',
    'postal_code': '62701',
    'country':     'United States',
    'phone':       '555-0199',
}


class CheckoutAuthGuardTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.url    = reverse('store:checkout')

    def test_unauthenticated_redirected_to_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f'{reverse("store:login")}?next={self.url}')

    def test_empty_cart_redirected(self):
        user = make_user()
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse('store:product_list'))


class OrderCreationTest(TestCase):
    def setUp(self):
        self.client  = Client()
        self.user    = make_user()
        self.product = make_product(price='25.00', stock=10)
        self.client.login(username='testuser', password='testpass123')
        # Put product in cart via session
        self._add_to_cart(self.product.pk, 2)

    def _add_to_cart(self, product_id, quantity):
        self.client.post(
            reverse('store:cart_add', kwargs={'product_id': product_id}),
            {'quantity': str(quantity)},
        )

    def test_checkout_page_200(self):
        response = self.client.get(reverse('store:checkout'))
        self.assertEqual(response.status_code, 200)

    def test_order_created_on_valid_post(self):
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        self.assertEqual(Order.objects.filter(user=self.user).count(), 1)

    def test_order_items_created(self):
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().quantity, 2)

    def test_cart_cleared_after_order(self):
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        cart = self.client.session.get('cart', {})
        self.assertEqual(cart, {})

    def test_order_total_calculated_server_side(self):
        """Total must equal 2 × $25.00 = $50.00 — calculated from DB, not browser."""
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total_amount, Decimal('50.00'))

    def test_stock_reduced_after_order(self):
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)  # started at 10, ordered 2

    def test_order_redirects_to_success_page(self):
        response = self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        order    = Order.objects.get(user=self.user)
        self.assertRedirects(response, reverse('store:order_success', kwargs={'order_id': order.pk}))

    def test_order_success_page_200(self):
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        order    = Order.objects.get(user=self.user)
        response = self.client.get(reverse('store:order_success', kwargs={'order_id': order.pk}))
        self.assertEqual(response.status_code, 200)


class StockValidationOnCheckoutTest(TestCase):
    def setUp(self):
        self.client  = Client()
        self.user    = make_user()
        self.product = make_product(price='10.00', stock=2)
        self.client.login(username='testuser', password='testpass123')

    def test_checkout_fails_when_stock_insufficient(self):
        # Manually inject a cart that requests more than available stock
        session = self.client.session
        session['cart'] = {
            str(self.product.pk): {
                'quantity': 99,
                'price':    '10.00',
                'name':     self.product.name,
                'image':    '',
                'slug':     self.product.slug,
            }
        }
        session.save()

        response = self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        # Should re-render checkout with error, not create an order
        self.assertEqual(Order.objects.filter(user=self.user).count(), 0)
        # Stock should be untouched
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)

    def test_product_set_unavailable_when_stock_reaches_zero(self):
        self.client.post(
            reverse('store:cart_add', kwargs={'product_id': self.product.pk}),
            {'quantity': '2'},
        )
        self.client.post(reverse('store:checkout'), VALID_SHIPPING)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 0)
        self.assertFalse(self.product.available)


# ===========================================================================
# 7. Order History — list, detail, user isolation
# ===========================================================================

class OrderHistoryTest(TestCase):
    def setUp(self):
        self.client  = Client()
        self.user1   = make_user('user1')
        self.user2   = make_user('user2')
        self.product = make_product(price='10.00', stock=50)

        # Create an order for user1
        self.order = Order.objects.create(
            user=self.user1,
            total_amount=Decimal('10.00'),
            shipping_full_name='User One',
            shipping_address='1 Test Lane',
            shipping_city='City',
            shipping_state='ST',
            shipping_postal_code='00001',
            shipping_country='Country',
            shipping_phone='000-0000',
        )
        OrderItem.objects.create(
            order=self.order, product=self.product,
            product_name=self.product.name, quantity=1, price=Decimal('10.00'),
        )

    def test_order_list_requires_login(self):
        response = self.client.get(reverse('store:order_list'))
        self.assertEqual(response.status_code, 302)

    def test_order_list_shows_user_orders(self):
        self.client.login(username='user1', password='testpass123')
        response = self.client.get(reverse('store:order_list'))
        self.assertContains(response, f'#{self.order.pk}')

    def test_order_list_does_not_show_other_users_orders(self):
        self.client.login(username='user2', password='testpass123')
        response = self.client.get(reverse('store:order_list'))
        self.assertNotContains(response, f'#{self.order.pk}')

    def test_order_detail_accessible_by_owner(self):
        self.client.login(username='user1', password='testpass123')
        response = self.client.get(reverse('store:order_detail', kwargs={'order_id': self.order.pk}))
        self.assertEqual(response.status_code, 200)

    def test_order_detail_returns_404_for_other_user(self):
        """User isolation: user2 must NOT see user1's order."""
        self.client.login(username='user2', password='testpass123')
        response = self.client.get(reverse('store:order_detail', kwargs={'order_id': self.order.pk}))
        self.assertEqual(response.status_code, 404)

    def test_order_detail_requires_login(self):
        response = self.client.get(reverse('store:order_detail', kwargs={'order_id': self.order.pk}))
        self.assertEqual(response.status_code, 302)

    def test_order_success_404_for_other_user(self):
        self.client.login(username='user2', password='testpass123')
        response = self.client.get(reverse('store:order_success', kwargs={'order_id': self.order.pk}))
        self.assertEqual(response.status_code, 404)


# ===========================================================================
# 8. Order total calculation
# ===========================================================================

class OrderTotalCalculationTest(TestCase):
    def setUp(self):
        self.user = make_user()
        self.order = Order.objects.create(
            user=self.user,
            total_amount=Decimal('0.00'),
            shipping_full_name='Test',
            shipping_address='1 St',
            shipping_city='City',
            shipping_state='ST',
            shipping_postal_code='00000',
            shipping_country='Country',
            shipping_phone='000',
        )
        self.product = make_product(price='15.00', stock=100)

    def test_calculate_total_single_item(self):
        OrderItem.objects.create(
            order=self.order, product=self.product,
            product_name=self.product.name, quantity=4, price=Decimal('15.00'),
        )
        total = self.order.calculate_total()
        self.assertEqual(total, Decimal('60.00'))

    def test_calculate_total_multiple_items(self):
        p2 = make_product('Second', '8.50', stock=10, slug='second')
        OrderItem.objects.create(
            order=self.order, product=self.product,
            product_name=self.product.name, quantity=2, price=Decimal('15.00'),
        )
        OrderItem.objects.create(
            order=self.order, product=p2,
            product_name=p2.name, quantity=3, price=Decimal('8.50'),
        )
        total = self.order.calculate_total()
        self.assertEqual(total, Decimal('55.50'))  # 30.00 + 25.50

    def test_order_uses_snapshot_price_not_current(self):
        """Price stored in OrderItem must not change when product price changes."""
        item = OrderItem.objects.create(
            order=self.order, product=self.product,
            product_name=self.product.name, quantity=1, price=Decimal('15.00'),
        )
        # Change current product price
        self.product.price = Decimal('999.00')
        self.product.save()
        # Item price should remain unchanged
        item.refresh_from_db()
        self.assertEqual(item.price, Decimal('15.00'))


# ===========================================================================
# 9. Profile
# ===========================================================================

class ProfileViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user   = make_user()
        self.url    = reverse('store:profile')

    def test_profile_requires_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)

    def test_profile_page_200(self):
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)

    def test_profile_update(self):
        self.client.login(username='testuser', password='testpass123')
        self.client.post(self.url, {
            'first_name':  'Updated',
            'last_name':   'Name',
            'email':       'updated@example.com',
            'phone':       '555-1234',
            'address':     '99 New Street',
            'city':        'Newtown',
            'state':       'NT',
            'postal_code': '99999',
            'country':     'Newland',
        })
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        profile = UserProfile.objects.get(user=self.user)
        self.assertEqual(profile.city, 'Newtown')

    def test_profile_shows_username(self):
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(self.url)
        self.assertContains(response, 'testuser')
