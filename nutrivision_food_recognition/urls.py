from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('accounts.urls')),
    path('', include('audit.urls')),
    path('', include('imaging.urls')),
    path('', include('training.urls')),
    path('', include('classification.urls')),
]

# Serve uploaded images (media files) while developing
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)