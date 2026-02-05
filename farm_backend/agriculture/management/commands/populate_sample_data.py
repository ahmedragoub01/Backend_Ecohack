"""
Sample data population script for ECO HACK
Run this script to populate the database with test data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from agriculture.models import Land, Crop, Expense
from datetime import date, timedelta
from decimal import Decimal

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate database with sample data for testing'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating sample data...')

        # Create test users
        self.stdout.write('Creating test users...')
        
        # Create farmer user
        farmer, created = User.objects.get_or_create(
            phone_number='+213555111111',
            defaults={
                'first_name': 'Ahmed',
                'last_name': 'Ragoub',
                'role': 'farmer',
            }
        )
        if created:
            farmer.set_password('farmer123')
            farmer.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created farmer: {farmer.phone_number}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Farmer already exists: {farmer.phone_number}'))

        # Create middleman user
        middleman, created = User.objects.get_or_create(
            phone_number='+213555222222',
            defaults={
                'first_name': 'Yacine',
                'last_name': 'Bek',
                'role': 'middleman',
            }
        )
        if created:
            middleman.set_password('middleman123')
            middleman.save()
            self.stdout.write(self.style.SUCCESS(f'✓ Created middleman: {middleman.phone_number}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Middleman already exists: {middleman.phone_number}'))

        # Create lands for farmer
        self.stdout.write('\nCreating lands...')
        
        land1, created = Land.objects.get_or_create(
            user=farmer,
            name='North Field',
            defaults={
                'area': Decimal('12.50'),
                'location': 'Ain Defla, Algeria',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created land: {land1.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Land already exists: {land1.name}'))

        land2, created = Land.objects.get_or_create(
            user=farmer,
            name='East Orchard',
            defaults={
                'area': Decimal('8.75'),
                'location': 'Blida, Algeria',
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created land: {land2.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Land already exists: {land2.name}'))

        # Create crops
        self.stdout.write('\nCreating crops...')
        
        crop1, created = Crop.objects.get_or_create(
            land=land1,
            name='Potato (Batata)',
            defaults={'area': Decimal('5.00')}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created crop: {crop1.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Crop already exists: {crop1.name}'))

        crop2, created = Crop.objects.get_or_create(
            land=land1,
            name='Carrots (Zrodia)',
            defaults={'area': Decimal('3.50')}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created crop: {crop2.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Crop already exists: {crop2.name}'))

        crop3, created = Crop.objects.get_or_create(
            land=land1,
            name='Tomatoes',
            defaults={'area': Decimal('4.00')}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created crop: {crop3.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Crop already exists: {crop3.name}'))

        crop4, created = Crop.objects.get_or_create(
            land=land2,
            name='Wheat',
            defaults={'area': Decimal('8.75')}
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'✓ Created crop: {crop4.name}'))
        else:
            self.stdout.write(self.style.WARNING(f'- Crop already exists: {crop4.name}'))

        # Create expenses
        self.stdout.write('\nCreating expenses...')
        
        # Land expenses
        expenses_data = [
            # Land 1 direct expenses
            (land1, None, 'Seeds purchase', Decimal('1500.00'), date.today() - timedelta(days=60)),
            (land1, None, 'Fertilizer', Decimal('2000.00'), date.today() - timedelta(days=50)),
            (land1, None, 'Irrigation system maintenance', Decimal('800.00'), date.today() - timedelta(days=40)),
            
            # Crop 1 expenses
            (None, crop1, 'Potato seeds', Decimal('1200.00'), date.today() - timedelta(days=55)),
            (None, crop1, 'Pesticides for potatoes', Decimal('450.00'), date.today() - timedelta(days=35)),
            (None, crop1, 'Labor costs', Decimal('2500.00'), date.today() - timedelta(days=25)),
            
            # Crop 2 expenses
            (None, crop2, 'Carrot seeds', Decimal('600.00'), date.today() - timedelta(days=54)),
            (None, crop2, 'Organic fertilizer', Decimal('400.00'), date.today() - timedelta(days=45)),
            
            # Crop 3 expenses
            (None, crop3, 'Tomato seedlings', Decimal('800.00'), date.today() - timedelta(days=52)),
            (None, crop3, 'Stakes and support', Decimal('300.00'), date.today() - timedelta(days=48)),
            (None, crop3, 'Pest control', Decimal('350.00'), date.today() - timedelta(days=30)),
            
            # Land 2 expenses
            (land2, None, 'Tractor rental', Decimal('1200.00'), date.today() - timedelta(days=65)),
            (land2, None, 'Land preparation', Decimal('800.00'), date.today() - timedelta(days=63)),
            
            # Crop 4 expenses
            (None, crop4, 'Wheat seeds', Decimal('2000.00'), date.today() - timedelta(days=70)),
            (None, crop4, 'NPK fertilizer', Decimal('1500.00'), date.today() - timedelta(days=60)),
            (None, crop4, 'Herbicides', Decimal('600.00'), date.today() - timedelta(days=45)),
        ]

        for land, crop, description, price, expense_date in expenses_data:
            expense, created = Expense.objects.get_or_create(
                land=land or (crop.land if crop else None),
                crop=crop,
                description=description,
                date=expense_date,
                defaults={'price': price}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created expense: {description} - ${price}'))
            else:
                self.stdout.write(self.style.WARNING(f'- Expense already exists: {description}'))

        # Update amounts
        self.stdout.write('\nUpdating calculated amounts...')
        for crop in Crop.objects.all():
            crop.update_amount()
        for land in Land.objects.all():
            land.update_total_amount()
        
        self.stdout.write(self.style.SUCCESS('\n✅ Sample data creation completed!'))
        self.stdout.write('\n📋 Test Credentials:')
        self.stdout.write('━' * 50)
        self.stdout.write('Farmer Account:')
        self.stdout.write(f'  Phone: +213555111111')
        self.stdout.write(f'  Password: farmer123')
        self.stdout.write('\nMiddleman Account:')
        self.stdout.write(f'  Phone: +213555222222')
        self.stdout.write(f'  Password: middleman123')
        self.stdout.write('━' * 50)
