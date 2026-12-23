from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.db import models

IMAGE_TYPES = {'.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.gif': 'image/gif', '.webp': 'image/webp'}


def attachment_upload_to(instance, filename):
    return f'private_messages/{uuid4().hex}{Path(filename).suffix.lower()}'


class Conversation(models.Model):
    contract = models.OneToOneField('contracts.Contract', on_delete=models.CASCADE, related_name='conversation')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-updated_at',)

    def __str__(self):
        return f'Messages · {self.contract.title}'


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='sent_contract_messages')
    body = models.TextField(max_length=4000, blank=True)
    attachment = models.FileField(upload_to=attachment_upload_to, blank=True)
    attachment_name = models.CharField(max_length=160, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('created_at', 'pk')
        indexes = [models.Index(fields=('conversation', 'created_at'), name='message_conv_created_idx')]

    def __str__(self):
        return f'Message {self.pk} · {self.conversation_id}'

    @property
    def is_image(self):
        return Path(self.attachment_name).suffix.lower() in IMAGE_TYPES

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError('Messages cannot be edited; send a follow-up message instead.')
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError('Messages cannot be deleted.')
