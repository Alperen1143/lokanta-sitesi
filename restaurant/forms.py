from django import forms
from django.core.exceptions import ValidationError

from .models import ContactMessage, Reservation
from .site_content import build_site_content


class ContactMessageForm(forms.ModelForm):
    website = forms.CharField(
        required=False,
        label='',
        widget=forms.TextInput(
            attrs={
                'tabindex': '-1',
                'autocomplete': 'off',
                'class': 'honeypot-field',
                'aria-hidden': 'true',
            }
        ),
    )

    class Meta:
        model = ContactMessage
        fields = ('full_name', 'phone', 'email', 'subject', 'message')
        labels = {
            'full_name': 'Ad soyad',
            'phone': 'Telefon',
            'email': 'E-posta',
            'subject': 'Konu',
            'message': 'Mesaj',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'phone': forms.TextInput(attrs={'autocomplete': 'tel', 'inputmode': 'tel'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'subject': forms.TextInput(),
            'message': forms.Textarea(attrs={'rows': 6}),
        }
        error_messages = {
            'full_name': {'required': 'Lütfen adınızı ve soyadınızı girin.'},
            'email': {'invalid': 'Lütfen geçerli bir e-posta adresi girin.'},
            'message': {'required': 'Lütfen mesajınızı yazın.'},
        }

    def __init__(self, *args, **kwargs):
        content = kwargs.pop('site_content', None) or build_site_content()
        super().__init__(*args, **kwargs)
        field_content = {
            'full_name': ('contact_full_name_label', 'contact_full_name_placeholder'),
            'phone': ('contact_phone_label', 'contact_phone_placeholder'),
            'email': ('contact_email_label', 'contact_email_placeholder'),
            'subject': ('contact_subject_label', 'contact_subject_placeholder'),
            'message': ('contact_message_label', 'contact_message_placeholder'),
        }
        for name, (label_key, placeholder_key) in field_content.items():
            self.fields[name].label = content[label_key]
            self.fields[name].widget.attrs['placeholder'] = content[placeholder_key]
        for field in self.visible_fields():
            if field.name != 'website':
                field.field.widget.attrs['class'] = 'form-control'

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise ValidationError('Form gönderilemedi. Lütfen tekrar deneyin.')
        return ''

    def clean(self):
        cleaned_data = super().clean()
        if not cleaned_data.get('phone') and not cleaned_data.get('email'):
            error = 'Telefon veya e-posta alanlarından en az birini doldurun.'
            self.add_error('phone', error)
            self.add_error('email', error)
        return cleaned_data


class ReservationForm(forms.ModelForm):
    website = forms.CharField(
        required=False,
        label='',
        widget=forms.TextInput(
            attrs={
                'tabindex': '-1', 'autocomplete': 'off',
                'class': 'honeypot-field', 'aria-hidden': 'true',
            }
        ),
    )

    class Meta:
        model = Reservation
        fields = (
            'full_name', 'phone', 'email', 'reservation_date',
            'reservation_time', 'guest_count', 'note',
        )
        labels = {
            'full_name': 'Ad soyad',
            'phone': 'Telefon',
            'email': 'E-posta',
            'reservation_date': 'Rezervasyon tarihi',
            'reservation_time': 'Rezervasyon saati',
            'guest_count': 'Kişi sayısı',
            'note': 'Notunuz',
        }
        widgets = {
            'full_name': forms.TextInput(attrs={'autocomplete': 'name'}),
            'phone': forms.TextInput(attrs={'autocomplete': 'tel', 'inputmode': 'tel'}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'reservation_date': forms.DateInput(attrs={'type': 'date'}),
            'reservation_time': forms.TimeInput(attrs={'type': 'time'}),
            'guest_count': forms.NumberInput(attrs={'min': 1, 'max': 20}),
            'note': forms.Textarea(attrs={'rows': 4}),
        }
        error_messages = {
            'full_name': {'required': 'Lütfen adınızı ve soyadınızı girin.'},
            'phone': {'required': 'Lütfen telefon numaranızı girin.'},
            'email': {'invalid': 'Lütfen geçerli bir e-posta adresi girin.'},
            'reservation_date': {'required': 'Lütfen rezervasyon tarihini seçin.'},
            'reservation_time': {'required': 'Lütfen rezervasyon saatini seçin.'},
            'guest_count': {
                'required': 'Lütfen kişi sayısını girin.',
                'min_value': 'Kişi sayısı en az 1 olmalıdır.',
                'max_value': 'Kişi sayısı en fazla 20 olabilir.',
            },
        }

    def __init__(self, *args, **kwargs):
        content = kwargs.pop('site_content', None) or build_site_content()
        super().__init__(*args, **kwargs)
        field_content = {
            'full_name': ('reservation_full_name_label', 'reservation_full_name_placeholder'),
            'phone': ('reservation_phone_label', 'reservation_phone_placeholder'),
            'email': ('reservation_email_label', 'reservation_email_placeholder'),
            'reservation_date': ('reservation_date_label', None),
            'reservation_time': ('reservation_time_label', None),
            'guest_count': ('reservation_guest_count_label', None),
            'note': ('reservation_note_label', 'reservation_note_placeholder'),
        }
        for name, (label_key, placeholder_key) in field_content.items():
            self.fields[name].label = content[label_key]
            if placeholder_key:
                self.fields[name].widget.attrs['placeholder'] = content[placeholder_key]
        self.fields['reservation_date'].widget.attrs['min'] = timezone.localdate().isoformat()
        for field in self.visible_fields():
            if field.name != 'website':
                field.field.widget.attrs['class'] = 'form-control'

    def clean_website(self):
        if self.cleaned_data.get('website'):
            raise ValidationError('Form gönderilemedi. Lütfen tekrar deneyin.')
        return ''
from django.utils import timezone
