"""
URL configuration for CodeAlpha E-commerce Store project.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('store.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Custom 404 and 500 handlers
handler404 = 'store.views.handler_404'
handler500 = 'store.views.handler_500'
