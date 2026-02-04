from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Expense, Crop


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
