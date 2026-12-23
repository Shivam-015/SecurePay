from pathlib import Path

from django import forms

from .models import IMAGE_TYPES, Message

ALLOWED_SUFFIXES = set(IMAGE_TYPES) | {'.pdf', '.docx', '.xlsx', '.pptx', '.txt', '.zip'}
MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ('body', 'attachment')
        widgets = {
            'body': forms.Textarea(attrs={'rows': 3, 'maxlength': 4000, 'placeholder': 'Write a clear update or question…'}),
            'attachment': forms.FileInput(attrs={'accept': ','.join(sorted(ALLOWED_SUFFIXES))}),
        }

    def clean_attachment(self):
        upload = self.cleaned_data.get('attachment')
        if upload:
            if Path(upload.name).suffix.lower() not in ALLOWED_SUFFIXES:
                raise forms.ValidationError('Attach an image, PDF, Word, Excel, PowerPoint, text or ZIP file.')
            if upload.size > MAX_ATTACHMENT_BYTES:
                raise forms.ValidationError('Attachments must be 10 MB or smaller.')
        return upload

    def clean(self):
        data = super().clean()
        if not data.get('body', '').strip() and not data.get('attachment') and 'attachment' not in self.errors:
            raise forms.ValidationError('Write a message or attach a file.')
        return data
