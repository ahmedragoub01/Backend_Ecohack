from rest_framework import serializers
from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer
from djoser.serializers import UserSerializer as BaseUserSerializer
from .models import Contact, Transaction, User, Land, Crop, Expense, Post, Image, Command


class UserCreateSerializer(BaseUserCreateSerializer):
    class Meta(BaseUserCreateSerializer.Meta):
        model = User
        fields = ('id', 'phone_number', 'first_name', 'last_name', 'role', 'password')


class UserSerializer(BaseUserSerializer):
    class Meta(BaseUserSerializer.Meta):
        model = User
        fields = ('id', 'phone_number', 'first_name', 'last_name', 'role', 'date_joined')
        read_only_fields = ('date_joined',)


class ImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Image
        fields = ('id', 'image', 'uploaded_at')
        read_only_fields = ('uploaded_at',)


class PostSerializer(serializers.ModelSerializer):
    images = ImageSerializer(many=True, read_only=True)
    uploaded_images = serializers.ListField(
        child=serializers.ImageField(),
        write_only=True,
        required=False
    )
    user = UserSerializer(read_only=True)
    commands_count = serializers.IntegerField(source='commands.count', read_only=True)
    
    class Meta:
        model = Post
        fields = (
            'id', 'user', 'description', 'is_published', 'is_available',
            'images', 'uploaded_images', 'commands_count',
            'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')
    
    def create(self, validated_data):
        uploaded_images = validated_data.pop('uploaded_images', [])
        post = Post.objects.create(**validated_data)
        
        for image in uploaded_images:
            Image.objects.create(post=post, image=image)
        
        return post



class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ('id', 'land', 'crop', 'description', 'price', 'date', 'created_at', 'updated_at')
        read_only_fields = ('created_at', 'updated_at')
    
    def validate(self, data):
        if not data.get('land') and not data.get('crop'):
            raise serializers.ValidationError("Expense must be associated with either Land or Crop")
        
        if data.get('crop') and data.get('land'):
            if data['crop'].land != data['land']:
                raise serializers.ValidationError("Crop must belong to the specified Land")
        
        return data
    
    def create(self, validated_data):
        crop = validated_data.get('crop')
        if crop and not validated_data.get('land'):
            validated_data['land'] = crop.land
        
        return super().create(validated_data)


class CropSerializer(serializers.ModelSerializer):
    expenses = ExpenseSerializer(many=True, read_only=True)
    expenses_count = serializers.IntegerField(source='expenses.count', read_only=True)
    
    class Meta:
        model = Crop
        fields = ('id', 'land', 'name', 'area', 'amount', 'expenses', 'expenses_count', 'created_at', 'updated_at')
        read_only_fields = ('amount', 'created_at', 'updated_at')


class CropListSerializer(serializers.ModelSerializer):
    expenses_count = serializers.IntegerField(source='expenses.count', read_only=True)
    
    class Meta:
        model = Crop
        fields = ('id', 'land', 'name', 'area', 'amount', 'expenses_count', 'created_at', 'updated_at')
        read_only_fields = ('amount', 'created_at', 'updated_at')


class LandSerializer(serializers.ModelSerializer):
    crops = CropListSerializer(many=True, read_only=True)
    expenses = ExpenseSerializer(many=True, read_only=True)
    user = UserSerializer(read_only=True)
    crops_count = serializers.IntegerField(source='crops.count', read_only=True)
    expenses_count = serializers.IntegerField(source='expenses.count', read_only=True)
    
    class Meta:
        model = Land
        fields = (
            'id', 'user', 'name', 'area', 'location', 'total_amount',
            'crops', 'expenses', 'crops_count', 'expenses_count',
            'created_at', 'updated_at'
        )
        read_only_fields = ('total_amount', 'created_at', 'updated_at')


class LandListSerializer(serializers.ModelSerializer):
    crops_count = serializers.IntegerField(source='crops.count', read_only=True)
    expenses_count = serializers.IntegerField(source='expenses.count', read_only=True)
    
    class Meta:
        model = Land
        fields = ('id', 'name', 'area', 'location', 'total_amount', 'crops_count', 'expenses_count', 'created_at')
        read_only_fields = ('total_amount', 'created_at')

class CommandSerializer(serializers.ModelSerializer):
    post_details = PostSerializer(source='post', read_only=True)
    middleman_details = UserSerializer(source='middleman', read_only=True)
    farmer_details = UserSerializer(source='farmer', read_only=True)
    
    class Meta:
        model = Command
        fields = (
            'id', 'post', 'post_details', 'middleman', 'middleman_details',
            'farmer', 'farmer_details', 'status', 'notes',
            'created_at', 'updated_at'
        )
        read_only_fields = ('farmer', 'created_at', 'updated_at')
    
    def validate(self, data):
        post = data.get('post')
        
        # Check if post is published and available
        if not post.is_published:
            raise serializers.ValidationError("Cannot command unpublished post")
        
        if not post.is_available:
            raise serializers.ValidationError("This post is no longer available")
        
        # Check if middleman already has command for this post
        middleman = self.context['request'].user
        if Command.objects.filter(post=post, middleman=middleman).exists():
            raise serializers.ValidationError("You already have a command for this post")
        
        return 

class CommandListSerializer(serializers.ModelSerializer):
    middleman_details = UserSerializer(source='middleman', read_only=True)
    post_description = serializers.CharField(source='post.description', read_only=True)
    
    class Meta:
        model = Command
        fields = (
            'id', 'post', 'post_description', 'middleman', 'middleman_details',
            'status', 'notes', 'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')

class ContactSerializer(serializers.ModelSerializer):
    contact_user_details = UserSerializer(source='contact_user', read_only=True)
    
    class Meta:
        model = Contact
        fields = (
            'id', 'phone_number', 'name', 'contact_user', 'contact_user_details',
            'is_connected', 'created_at', 'updated_at'
        )
        read_only_fields = ('contact_user', 'is_connected', 'created_at', 'updated_at')
    
    def create(self, validated_data):
        contact = Contact.objects.create(**validated_data)
        contact.check_and_connect()  # Try to connect immediately
        return contact

class TransactionSerializer(serializers.ModelSerializer):
    farmer_details = UserSerializer(source='farmer', read_only=True)
    middleman_details = UserSerializer(source='middleman', read_only=True)
    command_details = CommandListSerializer(source='command', read_only=True)
    
    class Meta:
        model = Transaction
        fields = (
            'id', 'farmer', 'farmer_details', 'middleman', 'middleman_details',
            'transaction_type', 'amount', 'description', 'date', 'command',
            'command_details', 'created_at', 'updated_at'
        )
        read_only_fields = ('created_at', 'updated_at')
    
    def validate(self, data):
        user = self.context['request'].user
        farmer = data.get('farmer')
        middleman = data.get('middleman')
        
        # User must be either farmer or middleman
        if user not in [farmer, middleman]:
            raise serializers.ValidationError("You must be part of this transaction")
        
        return data


class TransactionListSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source='farmer.first_name', read_only=True)
    middleman_name = serializers.CharField(source='middleman.first_name', read_only=True)
    
    class Meta:
        model = Transaction
        fields = (
            'id', 'farmer', 'farmer_name', 'middleman', 'middleman_name',
            'transaction_type', 'amount', 'description', 'date', 'created_at'
        )