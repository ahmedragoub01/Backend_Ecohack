from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Sum, Count, Q
from .models import Command, Contact, Land, Crop, Expense, Post, Image, Transaction
from .serializers import (
    CommandListSerializer, CommandSerializer, ContactSerializer, LandSerializer, LandListSerializer,
    CropSerializer, CropListSerializer,
    ExpenseSerializer, PostSerializer, TransactionListSerializer, TransactionSerializer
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
        user = self.request.user
        
        if user.role == 'middleman':
            # Middlemen see only published and available posts
            return Post.objects.filter(
                is_published=True,
                is_available=True
            ).exclude(
                user=user  # Don't show own posts
            ).select_related('user').prefetch_related('images')
        else:
            # Farmers see their own posts
            return Post.objects.filter(user=user).select_related('user').prefetch_related('images')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        """Publish a post to make it visible to middlemen"""
        post = self.get_object()
        post.is_published = True
        post.save(update_fields=['is_published'])
        return Response({'status': 'post published'})
    
    @action(detail=True, methods=['post'])
    def unpublish(self, request, pk=None):
        """Unpublish a post"""
        post = self.get_object()
        post.is_published = False
        post.save(update_fields=['is_published'])
        return Response({'status': 'post unpublished'})

class CommandViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'farmer':
            # Farmers see commands received
            return Command.objects.filter(farmer=user).select_related('post', 'middleman')
        else:
            # Middlemen see their commands
            return Command.objects.filter(middleman=user).select_related('post', 'farmer')
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CommandListSerializer
        return CommandSerializer
    
    def perform_create(self, serializer):
        # Only middlemen can create commands
        if self.request.user.role != 'middleman':
            return Response(
                {'error': 'Only middlemen can create commands'},
                status=status.HTTP_403_FORBIDDEN
            )
        serializer.save(middleman=self.request.user)
    
    @action(detail=True, methods=['post'])
    def mark_called(self, request, pk=None):
        """Farmer marks command as called"""
        command = self.get_object()
        if command.farmer != request.user:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        command.status = 'called'
        command.save(update_fields=['status'])
        return Response({'status': 'marked as called'})
    
    @action(detail=True, methods=['post'])
    def mark_done(self, request, pk=None):
        """Farmer marks command as done"""
        command = self.get_object()
        if command.farmer != request.user:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        command.status = 'done'
        command.save()  # Will trigger post.is_available = False
        return Response({'status': 'marked as done, post is now unavailable'})
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Farmer cancels command"""
        command = self.get_object()
        if command.farmer != request.user:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        
        command.status = 'cancelled'
        command.save(update_fields=['status'])
        return Response({'status': 'command cancelled'})
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get command statistics for farmer"""
        if request.user.role != 'farmer':
            return Response({'error': 'Only for farmers'}, status=status.HTTP_403_FORBIDDEN)
        
        commands = Command.objects.filter(farmer=request.user)
        
        stats = {
            'total_commands': commands.count(),
            'pending': commands.filter(status='pending').count(),
            'called': commands.filter(status='called').count(),
            'done': commands.filter(status='done').count(),
            'cancelled': commands.filter(status='cancelled').count(),
            'unique_middlemen': commands.values('middleman').distinct().count(),
            'middlemen_list': []
        }
        
        # Get list of middlemen with command counts
        middlemen_data = commands.values(
            'middleman__id',
            'middleman__phone_number',
            'middleman__first_name',
            'middleman__last_name'
        ).annotate(
            command_count=Count('id')
        )
        
        stats['middlemen_list'] = list(middlemen_data)
        
        return Response(stats)

class ContactViewSet(viewsets.ModelViewSet):
    serializer_class = ContactSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Contact.objects.filter(user=self.request.user).select_related('contact_user')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def check_connection(self, request, pk=None):
        """Manually check if contact has registered"""
        contact = self.get_object()
        connected = contact.check_and_connect()
        
        if connected:
            return Response({
                'status': 'connected',
                'message': f'{contact.name} has an account and is now connected'
            })
        else:
            return Response({
                'status': 'not_connected',
                'message': f'{contact.name} does not have an account yet'
            })
    
    @action(detail=False, methods=['get'])
    def connected_only(self, request):
        """Get only connected contacts"""
        contacts = self.get_queryset().filter(is_connected=True)
        serializer = self.get_serializer(contacts, many=True)
        return Response(serializer.data)

class TransactionViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        queryset = Transaction.objects.filter(
            Q(farmer=user) | Q(middleman=user)
        ).select_related('farmer', 'middleman', 'command')
        
        # Filters
        contact_id = self.request.query_params.get('contact', None)
        transaction_type = self.request.query_params.get('type', None)
        
        if contact_id:
            queryset = queryset.filter(
                Q(farmer_id=contact_id) | Q(middleman_id=contact_id)
            )
        
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type)
        
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'list':
            return TransactionListSerializer
        return TransactionSerializer
    
    @action(detail=False, methods=['get'])
    def with_contact(self, request):
        """Get transactions with specific contact"""
        contact_id = request.query_params.get('contact_id')
        
        if not contact_id:
            return Response(
                {'error': 'contact_id parameter required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        transactions = self.get_queryset().filter(
            Q(farmer_id=contact_id) | Q(middleman_id=contact_id)
        )
        
        serializer = self.get_serializer(transactions, many=True)
        
        # Calculate summary
        total_sales = transactions.filter(transaction_type='sale').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        total_purchases = transactions.filter(transaction_type='purchase').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        total_payments = transactions.filter(transaction_type='payment').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        total_debts = transactions.filter(transaction_type='debt').aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        return Response({
            'transactions': serializer.data,
            'summary': {
                'total_sales': total_sales,
                'total_purchases': total_purchases,
                'total_payments': total_payments,
                'total_debts': total_debts,
                'balance': total_sales - total_purchases + total_payments - total_debts
            }
        })
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get overall transaction summary"""
        transactions = self.get_queryset()
        
        summary = {
            'total_transactions': transactions.count(),
            'by_type': {},
            'total_amount': transactions.aggregate(total=Sum('amount'))['total'] or 0
        }
        
        for trans_type, _ in Transaction.TRANSACTION_TYPES:
            count = transactions.filter(transaction_type=trans_type).count()
            total = transactions.filter(transaction_type=trans_type).aggregate(
                total=Sum('amount')
            )['total'] or 0
            
            summary['by_type'][trans_type] = {
                'count': count,
                'total_amount': total
            }
        
        return Response(summary)

