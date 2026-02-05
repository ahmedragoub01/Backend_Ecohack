from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from rest_framework.routers import DefaultRouter
from agriculture.views import (
    LandViewSet, CropViewSet, ExpenseViewSet, PostViewSet,
    CommandViewSet, ContactViewSet, TransactionViewSet  # NEW
)

router = DefaultRouter()
router.register('lands', LandViewSet, basename='land')
router.register('crops', CropViewSet, basename='crop')
router.register('expenses', ExpenseViewSet, basename='expense')
router.register('posts', PostViewSet, basename='post')
router.register('commands', CommandViewSet, basename='command')  # NEW
router.register('contacts', ContactViewSet, basename='contact')  # NEW
router.register('transactions', TransactionViewSet, basename='transaction')  # NEW

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('djoser.urls')),
    path('api/auth/', include('djoser.urls.jwt')),
    path('api/', include(router.urls)),
]