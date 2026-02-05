from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Expense, Crop, User, Contact


@receiver([post_save, post_delete], sender=Expense)
def update_amounts_on_expense_change(sender, instance, **kwargs):
    if instance.crop:
        instance.crop.update_amount()
        instance.crop.land.update_total_amount()
    elif instance.land:
        instance.land.update_total_amount()


@receiver([post_save, post_delete], sender=Crop)
def update_land_on_crop_change(sender, instance, **kwargs):
    if instance.land:
        instance.land.update_total_amount()



@receiver(post_save, sender=User)
def connect_existing_contacts(sender, instance, created, **kwargs):
    if created:
        # Find all contacts with this phone number and connect them
        pending_contacts = Contact.objects.filter(
            phone_number=instance.phone_number,
            is_connected=False
        )
        
        for contact in pending_contacts:
            contact.contact_user = instance
            contact.is_connected = True
            contact.save(update_fields=['contact_user', 'is_connected'])
