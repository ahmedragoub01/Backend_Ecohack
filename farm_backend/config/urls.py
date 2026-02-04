from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from agriculture.views import LandViewSet, CropViewSet, ExpenseViewSet, PostViewSet

router = DefaultRouter()
router.register('lands', LandViewSet, basename='land')
router.register('crops', CropViewSet, basename='crop')
router.register('expenses', ExpenseViewSet, basename='expense')
router.register('posts', PostViewSet, basename='post')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('djoser.urls')),
    path('api/auth/', include('djoser.urls.jwt')),
    path('api/', include(router.urls)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
