from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.core.validators import RegexValidator


class UserManager(BaseUserManager):
    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError('Phone number is required')
        
        user = self.model(phone_number=phone_number, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        
        return self.create_user(phone_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    ROLE_CHOICES = [
        ('farmer', 'Farmer'),
        ('middleman', 'Middleman'),
    ]
    
    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message="Phone number must be entered in the format: '+213xxxxxxxxx'. Up to 15 digits allowed."
    )
    
    phone_number = models.CharField(
        validators=[phone_regex],
        max_length=17,
        unique=True
    )
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='farmer')
    
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)
    
    objects = UserManager()
    
    USERNAME_FIELD = 'phone_number'
    REQUIRED_FIELDS = ['first_name', 'last_name', 'role']
    
    class Meta:
        db_table = 'users'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return self.phone_number


class Land(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='lands')
    name = models.CharField(max_length=255)
    area = models.DecimalField(max_digits=10, decimal_places=2, help_text="Area in hectares")
    location = models.TextField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'land'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.user.phone_number}"
    
    def update_total_amount(self):
        """Recalculate total amount from direct expenses and all crops"""
        from django.db.models import Sum
        
        # Direct land expenses
        land_expenses = self.expenses.aggregate(total=Sum('price'))['total'] or 0
        
        # Sum of all crop amounts
        crop_amounts = self.crops.aggregate(total=Sum('amount'))['total'] or 0
        
        self.total_amount = land_expenses + crop_amounts
        self.save(update_fields=['total_amount'])


class Crop(models.Model):
    land = models.ForeignKey(Land, on_delete=models.CASCADE, related_name='crops')
    name = models.CharField(max_length=255)
    area = models.DecimalField(max_digits=10, decimal_places=2, help_text="Area in hectares")
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'crop'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} on {self.land.name}"
    
    def update_amount(self):
        """Recalculate amount from crop expenses"""
        from django.db.models import Sum
        
        crop_expenses = self.expenses.aggregate(total=Sum('price'))['total'] or 0
        self.amount = crop_expenses
        self.save(update_fields=['amount'])


class Expense(models.Model):
    land = models.ForeignKey(
        Land,
        on_delete=models.CASCADE,
        related_name='expenses',
        null=True,
        blank=True
    )
    crop = models.ForeignKey(
        Crop,
        on_delete=models.CASCADE,
        related_name='expenses',
        null=True,
        blank=True
    )
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'expenses'
        ordering = ['-date']
    
    def __str__(self):
        if self.crop:
            return f"Expense for {self.crop.name} - {self.price}"
        return f"Expense for {self.land.name} - {self.price}"
    
    def clean(self):
        from django.core.exceptions import ValidationError
        
        if not self.land and not self.crop:
            raise ValidationError('Expense must be associated with either Land or Crop')
        
        if self.crop and not self.land:
            self.land = self.crop.land
    
    def save(self, *args, **kwargs):
        self.clean()
        is_new = self.pk is None
        old_price = None
        
        if not is_new:
            old_expense = Expense.objects.get(pk=self.pk)
            old_price = old_expense.price
        
        super().save(*args, **kwargs)
        
        # Update amounts
        if self.crop:
            self.crop.update_amount()
            self.crop.land.update_total_amount()
        elif self.land:
            self.land.update_total_amount()


class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    description = models.TextField()
    is_published = models.BooleanField(default=False)  # NEW
    is_available = models.BooleanField(default=True)   # NEW - if marked as done, becomes False
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'posts'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Post by {self.user.phone_number} at {self.created_at}"


# NEW: Command Model
class Command(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('called', 'Called'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ]
    
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='commands')
    middleman = models.ForeignKey(User, on_delete=models.CASCADE, related_name='commands_made')
    farmer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='commands_received')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, null=True)  # Middleman can add notes
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'commands'
        ordering = ['-created_at']
        unique_together = ['post', 'middleman']  # One command per middleman per post
    
    def __str__(self):
        return f"Command by {self.middleman.phone_number} on Post {self.post.id}"
    
    def save(self, *args, **kwargs):
        # Auto-set farmer from post
        if not self.farmer_id:
            self.farmer = self.post.user
        
        # If marked as done, make post unavailable
        if self.status == 'done':
            self.post.is_available = False
            self.post.save(update_fields=['is_available'])
        
        super().save(*args, **kwargs)



class Contact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contacts')
    phone_number = models.CharField(max_length=17)
    name = models.CharField(max_length=255)
    contact_user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='contact_of'
    )  # If contact has account
    is_connected = models.BooleanField(default=False)  # True if contact_user exists
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'contacts'
        ordering = ['name']
        unique_together = ['user', 'phone_number']
    
    def __str__(self):
        return f"{self.name} ({self.phone_number}) - {self.user.phone_number}'s contact"
    
    def check_and_connect(self):
        """Check if phone number has registered and connect"""
        try:
            registered_user = User.objects.get(phone_number=self.phone_number)
            self.contact_user = registered_user
            self.is_connected = True
            self.save(update_fields=['contact_user', 'is_connected'])
            return True
        except User.DoesNotExist:
            return False
        


class Transaction(models.Model):
    TRANSACTION_TYPES = [
        ('sale', 'Sale'),
        ('purchase', 'Purchase'),
        ('payment', 'Payment'),
        ('debt', 'Debt'),
    ]
    
    farmer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='farmer_transactions')
    middleman = models.ForeignKey(User, on_delete=models.CASCADE, related_name='middleman_transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.TextField()
    date = models.DateField()
    command = models.ForeignKey(
        Command, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='transactions'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'transactions'
        ordering = ['-date', '-created_at']
    
    def __str__(self):
        return f"{self.transaction_type} - {self.amount} ({self.farmer.phone_number} <-> {self.middleman.phone_number})"
    


class Image(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='posts/%Y/%m/%d/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'images'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"Image for post {self.post.id}"
