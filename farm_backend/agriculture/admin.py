from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Command, Contact, Transaction, User, Land, Crop, Expense, Post, Image


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('phone_number', 'first_name', 'last_name', 'role', 'is_staff', 'date_joined')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('phone_number', 'first_name', 'last_name')
    ordering = ('-date_joined',)
    
    fieldsets = (
        (None, {'fields': ('phone_number', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'role')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone_number', 'password1', 'password2', 'first_name', 'last_name', 'role'),
        }),
    )


@admin.register(Land)
class LandAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'area', 'total_amount', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name', 'user__phone_number')
    readonly_fields = ('total_amount', 'created_at', 'updated_at')


@admin.register(Crop)
class CropAdmin(admin.ModelAdmin):
    list_display = ('name', 'land', 'area', 'amount', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('name', 'land__name')
    readonly_fields = ('amount', 'created_at', 'updated_at')


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'price', 'date', 'land', 'crop')
    list_filter = ('date', 'created_at')
    search_fields = ('description',)
    readonly_fields = ('created_at', 'updated_at')


class ImageInline(admin.TabularInline):
    model = Image
    extra = 1


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ('user', 'description', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('description', 'user__phone_number')
    inlines = [ImageInline]

@admin.register(Command)
class CommandAdmin(admin.ModelAdmin):
    list_display = ('id', 'post', 'middleman', 'farmer', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('middleman__phone_number', 'farmer__phone_number')
    readonly_fields = ('created_at', 'updated_at')


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'phone_number', 'user', 'is_connected', 'contact_user')
    list_filter = ('is_connected',)
    search_fields = ('name', 'phone_number', 'user__phone_number')
    readonly_fields = ('is_connected', 'created_at', 'updated_at')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('id', 'farmer', 'middleman', 'transaction_type', 'amount', 'date')
    list_filter = ('transaction_type', 'date')
    search_fields = ('farmer__phone_number', 'middleman__phone_number', 'description')
    readonly_fields = ('created_at', 'updated_at')
