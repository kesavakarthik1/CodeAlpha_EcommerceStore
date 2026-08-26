"""
URL configuration for the store app.
All URLs are namespaced under 'store'.
"""

from django.urls import path
from . import views

app_name = 'store'

urlpatterns = [
    # ------------------------------------------------------------------
    # Home
    # ------------------------------------------------------------------
    path('', views.home, name='home'),

    # ------------------------------------------------------------------
    # Products
    # ------------------------------------------------------------------
    path('products/', views.product_list, name='product_list'),
    path('products/category/<slug:category_slug>/', views.product_list, name='products_by_category'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),

    # ------------------------------------------------------------------
    # Cart
    # ------------------------------------------------------------------
    path('cart/', views.cart_detail, name='cart_detail'),
    path('cart/add/<int:product_id>/', views.cart_add, name='cart_add'),
    path('cart/remove/<int:product_id>/', views.cart_remove, name='cart_remove'),
    path('cart/update/<int:product_id>/', views.cart_update, name='cart_update'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),

    # ------------------------------------------------------------------
    # Checkout & Orders
    # ------------------------------------------------------------------
    path('checkout/', views.checkout, name='checkout'),
    path('order/success/<int:order_id>/', views.order_success, name='order_success'),
    path('orders/', views.order_list, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    # ------------------------------------------------------------------
    # User profile
    # ------------------------------------------------------------------
    path('profile/', views.profile_view, name='profile'),
]
