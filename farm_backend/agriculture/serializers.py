from rest_framework import serializers
from djoser.serializers import UserCreateSerializer as BaseUserCreateSerializer
from djoser.serializers import UserSerializer as BaseUserSerializer
from .models import User, Land, Crop, Expense, Post, Image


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
    
    class Meta:
        model = Post
        fields = ('id', 'user', 'description', 'images', 'uploaded_images', 'created_at', 'updated_at')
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
