"""Signal receivers for the users app."""

from __future__ import annotations

from django.contrib.auth.models import User
from django.db.models import Model, signals
from django.dispatch import receiver

from .models import ApiKey


@receiver(signals.post_save)
def revoke_api_key(sender: type[Model], instance: Model, **kwargs):
    """
    Receive a signal when a user has been saved.

    If the password of the user was changed,
    delete their :class:`~users.models.ApiKey`.

    :param sender: The model class that sent the signal.
    :param instance: The instance of the model.
    """
    if issubclass(sender, User) and \
            getattr(instance, '_password', None) is not None:
        ApiKey.objects.filter(user_id=instance.pk).delete()


__all__ = ['revoke_api_key']
