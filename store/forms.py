"""
Forms for the CodeAlpha E-commerce Store.
Covers: user registration, login, profile update, checkout, and product search.
"""

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .models import UserProfile, Order


# ---------------------------------------------------------------------------
# Authentication forms
# ---------------------------------------------------------------------------

class UserRegistrationForm(forms.ModelForm):
    """
    Registration form that collects first/last name, email, username,
    password and password confirmation.
    """
    first_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'First name',
            'autocomplete': 'given-name',
        }),
    )
    last_name = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Last name',
            'autocomplete': 'family-name',
        }),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-input',
            'placeholder': 'Email address',
            'autocomplete': 'email',
        }),
    )
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Username',
            'autocomplete': 'username',
        }),
    )
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Password (min. 8 characters)',
            'autocomplete': 'new-password',
        }),
    )
    password2 = forms.CharField(
        label='Confirm password',
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password',
        }),
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'username', 'email', 'password1', 'password2']

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise ValidationError('This username is already taken. Please choose another.')
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('An account with this email already exists.')
        return email

    def clean_password1(self):
        password1 = self.cleaned_data.get('password1')
        if password1 and len(password1) < 8:
            raise ValidationError('Password must be at least 8 characters long.')
        return password1

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise ValidationError({'password2': 'Passwords do not match.'})
        return cleaned_data

    def save(self, commit=True):
        user = User(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
        )
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    """
    Login form — extends Django's built-in AuthenticationForm so we keep
    all the built-in validation while applying our own widget styles.
    """
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Username',
            'autocomplete': 'username',
            'autofocus': True,
        }),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-input',
            'placeholder': 'Password',
            'autocomplete': 'current-password',
        }),
    )


# ---------------------------------------------------------------------------
# Profile form
# ---------------------------------------------------------------------------

class UserProfileForm(forms.ModelForm):
    """Form to update the extended UserProfile fields."""
    first_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'First name'}),
    )
    last_name = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Last name'}),
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'Email address'}),
    )

    class Meta:
        model = UserProfile
        fields = ['phone', 'address', 'city', 'state', 'postal_code', 'country']
        widgets = {
            'phone':       forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Phone number'}),
            'address':     forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Street address'}),
            'city':        forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'City'}),
            'state':       forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'State / Province'}),
            'postal_code': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Postal / ZIP code'}),
            'country':     forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Country'}),
        }


# ---------------------------------------------------------------------------
# Checkout form
# ---------------------------------------------------------------------------

class CheckoutForm(forms.Form):
    """
    Collects shipping information during checkout.
    All fields are validated server-side; no prices are submitted by the browser.
    """
    full_name = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Full name',
            'autocomplete': 'name',
        }),
    )
    address = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Street address',
            'autocomplete': 'street-address',
        }),
    )
    city = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'City',
            'autocomplete': 'address-level2',
        }),
    )
    state = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'State / Province',
            'autocomplete': 'address-level1',
        }),
    )
    postal_code = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Postal / ZIP code',
            'autocomplete': 'postal-code',
        }),
    )
    country = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Country',
            'autocomplete': 'country-name',
        }),
    )
    phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-input',
            'placeholder': 'Phone number',
            'autocomplete': 'tel',
        }),
    )

    def clean_phone(self):
        phone = self.cleaned_data.get('phone', '').strip()
        # Allow digits, spaces, +, -, (, )
        allowed = set('0123456789 +-.()')
        if not all(ch in allowed for ch in phone):
            raise ValidationError('Enter a valid phone number.')
        if len(phone.replace(' ', '').replace('-', '').replace('(', '').replace(')', '').replace('+', '').replace('.', '')) < 7:
            raise ValidationError('Phone number is too short.')
        return phone

    def clean_postal_code(self):
        postal_code = self.cleaned_data.get('postal_code', '').strip()
        if len(postal_code) < 3:
            raise ValidationError('Enter a valid postal code.')
        return postal_code


# ---------------------------------------------------------------------------
# Product search / filter form
# ---------------------------------------------------------------------------

class ProductSearchForm(forms.Form):
    """Simple search + category filter form used on the product listing page."""
    q = forms.CharField(
        required=False,
        label='Search',
        widget=forms.TextInput(attrs={
            'class': 'search-input',
            'placeholder': 'Search products…',
        }),
    )
    category = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
    )
    min_price = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-input price-input',
            'placeholder': 'Min price',
            'step': '0.01',
        }),
    )
    max_price = forms.DecimalField(
        required=False,
        min_value=0,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-input price-input',
            'placeholder': 'Max price',
            'step': '0.01',
        }),
    )
