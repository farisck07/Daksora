import io
import re
import uuid
from PIL import Image, ImageOps
from django import forms
from django.contrib.auth.models import User
from django.core.files.base import ContentFile

class AccountForm(forms.Form):
    username = forms.CharField(max_length=150, validators=User._meta.get_field('username').validators)
    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField()
    country_code = forms.CharField(max_length=10, required=False, initial='+91')
    phone = forms.CharField(max_length=20, required=False)
    home_city = forms.CharField(max_length=80, required=False)
    bio = forms.CharField(max_length=240, required=False, widget=forms.Textarea(attrs={'rows': 3}))
    avatar = forms.ImageField(required=False)
    remove_avatar = forms.BooleanField(required=False)

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields['avatar'].widget.attrs.update({'data-avatar-input':'', 'accept':'image/jpeg,image/png,image/webp'})
        for name, field in self.fields.items():
            if name not in ['avatar', 'remove_avatar']:
                field.widget.attrs.update({'class': 'pa-input', 'autocomplete': {'first_name':'given-name','last_name':'family-name','email':'email','phone':'tel-national'}.get(name, 'off')})

    def clean_username(self):
        value = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=value).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError('That username is already taken.')
        return value

    def clean_email(self):
        value = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=value).exclude(pk=self.user.pk).exists():
            raise forms.ValidationError('Another account already uses this email.')
        return value

    def clean_phone(self):
        value = self.cleaned_data['phone'].strip()
        if value and not re.fullmatch(r'[0-9 ()-]{6,20}', value):
            raise forms.ValidationError('Enter a valid phone number.')
        return value

    def clean_country_code(self):
        value = self.cleaned_data['country_code'].strip()
        if value and not re.fullmatch(r'\+[0-9]{1,4}', value):
            raise forms.ValidationError('Use a dial code such as +91.')
        return value

    def clean_avatar(self):
        upload = self.cleaned_data.get('avatar')
        if not upload:
            return None
        if upload.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Choose a photo smaller than 2 MB.')
        try:
            upload.seek(0)
            image = Image.open(upload)
            if image.format not in ['JPEG', 'PNG', 'WEBP'] or image.width * image.height > 20000000:
                raise ValueError()
            image = ImageOps.exif_transpose(image).convert('RGB')
            image.thumbnail((640,640))
            out = io.BytesIO()
            image.save(out, 'JPEG', quality=88)
            return ContentFile(out.getvalue(), name=uuid.uuid4().hex + '.jpg')
        except Exception:
            raise forms.ValidationError('Choose a valid JPG, PNG or WebP photo.')
