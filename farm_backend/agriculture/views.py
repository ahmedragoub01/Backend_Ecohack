from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Count, Q
from .models import Land, Crop, Expense, Post, Image
from .serializers import (
    LandSerializer, LandListSerializer,
    CropSerializer, CropListSerializer,
    ExpenseSerializer, PostSerializer
)


class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        
        if hasattr(obj, 'user'):
            return obj.user == request.user
        elif hasattr(obj, 'land'):
            return obj.land.user == request.user
        
        return False


class LandViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    
    def get_queryset(self):
        return Land.objects.filter(user=self.request.user).prefetch_related('crops', 'expenses')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return LandListSerializer
        return LandSerializer
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['get'])
    def statistics(self, request, pk=None):
        land = self.get_object()
        
        stats = {
            'total_amount': land.total_amount,
            'total_crops': land.crops.count(),
            'total_land_expenses': land.expenses.aggregate(total=Sum('price'))['total'] or 0,
            'total_crop_expenses': Expense.objects.filter(crop__land=land).aggregate(total=Sum('price'))['total'] or 0,
            'crops_breakdown': []
        }
        
        for crop in land.crops.all():
            crop_data = {
                'name': crop.name,
                'area': crop.area,
                'amount': crop.amount,
                'expenses_count': crop.expenses.count()
            }
            stats['crops_breakdown'].append(crop_data)
        
        return Response(stats)


class CropViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    
    def get_queryset(self):
        queryset = Crop.objects.filter(land__user=self.request.user)
        
        land_id = self.request.query_params.get('land', None)
        if land_id is not None:
            queryset = queryset.filter(land_id=land_id)
        
        return queryset.prefetch_related('expenses')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CropListSerializer
        return CropSerializer
    
    @action(detail=True, methods=['get'])
    def expenses_summary(self, request, pk=None):
        crop = self.get_object()
        
        summary = {
            'crop_name': crop.name,
            'total_expenses': crop.amount,
            'expenses_count': crop.expenses.count(),
            'expenses': ExpenseSerializer(crop.expenses.all(), many=True).data
        }
        
        return Response(summary)


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    
    def get_queryset(self):
        queryset = Expense.objects.filter(
            Q(land__user=self.request.user) | Q(crop__land__user=self.request.user)
        ).select_related('land', 'crop')
        
        land_id = self.request.query_params.get('land', None)
        crop_id = self.request.query_params.get('crop', None)
        
        if land_id is not None:
            queryset = queryset.filter(land_id=land_id)
        
        if crop_id is not None:
            queryset = queryset.filter(crop_id=crop_id)
        
        return queryset
    
    def perform_create(self, serializer):
        expense = serializer.save()
        
        # Verify ownership
        if expense.land:
            if expense.land.user != self.request.user:
                expense.delete()
                return Response(
                    {'error': 'You do not have permission to add expenses to this land'},
                    status=status.HTTP_403_FORBIDDEN
                )
        elif expense.crop:
            if expense.crop.land.user != self.request.user:
                expense.delete()
                return Response(
                    {'error': 'You do not have permission to add expenses to this crop'},
                    status=status.HTTP_403_FORBIDDEN
                )


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    
    def get_queryset(self):
        return Post.objects.all().select_related('user').prefetch_related('images')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
