"""
Admin configuration for the CodeAlpha E-commerce Store.
Registers Category, Product, Order, OrderItem, and UserProfile
with rich list displays, filters, and search.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe

from .models import Category, Product, Order, OrderItem, UserProfile


# ---------------------------------------------------------------------------
# Site header customisation
# ---------------------------------------------------------------------------
admin.site.site_header = 'CodeAlpha E-commerce Admin'
admin.site.site_title  = 'CodeAlpha Store Admin'
admin.site.index_title = 'Store Administration'


# ---------------------------------------------------------------------------
# Category
# ---------------------------------------------------------------------------
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display   = ('name', 'slug', 'product_count', 'created_at')
    list_display_links = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    search_fields  = ('name',)
    ordering       = ('name',)

    def product_count(self, obj):
        count = obj.products.filter(available=True).count()
        url = (
            reverse('admin:store_product_changelist')
            + f'?category__id__exact={obj.pk}'
        )
        return format_html('<a href="{}">{} product(s)</a>', url, count)
    product_count.short_description = 'Products'


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display   = (
        'thumbnail', 'name', 'category', 'price',
        'stock', 'available', 'created_at', 'updated_at',
    )
    list_display_links = ('name',)
    list_filter    = ('available', 'category', 'created_at')
    list_editable  = ('price', 'stock', 'available')
    search_fields  = ('name', 'description', 'category__name')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at', 'preview_image')
    ordering       = ('name',)
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'category', 'description'),
        }),
        ('Pricing & Stock', {
            'fields': ('price', 'stock', 'available'),
        }),
        ('Image', {
            'fields': ('image', 'preview_image'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def thumbnail(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width:50px;height:50px;object-fit:cover;border-radius:4px;" />',
                obj.image.url,
            )
        return '—'
    thumbnail.short_description = 'Image'

    def preview_image(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width:300px;max-height:300px;object-fit:contain;" />',
                obj.image.url,
            )
        return 'No image uploaded.'
    preview_image.short_description = 'Current Image'


# ---------------------------------------------------------------------------
# OrderItem inline
# ---------------------------------------------------------------------------
class OrderItemInline(admin.TabularInline):
    model  = OrderItem
    extra  = 0
    readonly_fields = ('product', 'product_name', 'quantity', 'price', 'subtotal')
    fields = ('product', 'product_name', 'quantity', 'price', 'subtotal')
    can_delete = False

    def subtotal(self, obj):
        return f'${obj.get_subtotal():.2f}'
    subtotal.short_description = 'Subtotal'


# ---------------------------------------------------------------------------
# Order
# ---------------------------------------------------------------------------
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display   = (
        'id', 'user_link', 'status', 'total_amount',
        'shipping_full_name', 'shipping_city', 'shipping_country',
        'created_at',
    )
    list_display_links = ('id',)
    list_filter    = ('status', 'created_at')
    search_fields  = (
        'user__username', 'user__email',
        'shipping_full_name', 'shipping_city', 'shipping_country',
    )
    readonly_fields = (
        'user', 'total_amount', 'created_at', 'updated_at',
        'shipping_full_name', 'shipping_address', 'shipping_city',
        'shipping_state', 'shipping_postal_code', 'shipping_country',
        'shipping_phone',
    )
    list_editable  = ('status',)
    ordering       = ('-created_at',)
    inlines        = [OrderItemInline]
    fieldsets = (
        ('Order Info', {
            'fields': ('user', 'status', 'total_amount', 'created_at', 'updated_at'),
        }),
        ('Shipping Information', {
            'fields': (
                'shipping_full_name', 'shipping_address', 'shipping_city',
                'shipping_state', 'shipping_postal_code', 'shipping_country',
                'shipping_phone',
            ),
        }),
    )

    def user_link(self, obj):
        url = reverse('admin:auth_user_change', args=[obj.user.pk])
        return format_html('<a href="{}">{}</a>', url, obj.user.username)
    user_link.short_description = 'User'


# ---------------------------------------------------------------------------
# OrderItem (standalone, for bulk review)
# ---------------------------------------------------------------------------
@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display   = ('id', 'order_link', 'product_name', 'quantity', 'price', 'subtotal_display')
    list_filter    = ('order__status',)
    search_fields  = ('product_name', 'order__user__username')
    readonly_fields = ('order', 'product', 'product_name', 'quantity', 'price')

    def order_link(self, obj):
        url = reverse('admin:store_order_change', args=[obj.order.pk])
        return format_html('<a href="{}">Order #{}</a>', url, obj.order.pk)
    order_link.short_description = 'Order'

    def subtotal_display(self, obj):
        return f'${obj.get_subtotal():.2f}'
    subtotal_display.short_description = 'Subtotal'


# ---------------------------------------------------------------------------
# UserProfile
# ---------------------------------------------------------------------------
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display   = ('user', 'phone', 'city', 'country', 'created_at')
    search_fields  = ('user__username', 'user__email', 'city', 'country')
    readonly_fields = ('user', 'created_at', 'updated_at')
    ordering       = ('user__username',)
