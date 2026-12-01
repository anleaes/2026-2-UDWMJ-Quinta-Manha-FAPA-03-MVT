from django import forms

from .models import Pagamento


class PagamentoForm(forms.ModelForm):
    class Meta:
        model = Pagamento
        fields = ('forma_pagamento',)

        widgets = {
            'forma_pagamento': forms.RadioSelect(),
        }