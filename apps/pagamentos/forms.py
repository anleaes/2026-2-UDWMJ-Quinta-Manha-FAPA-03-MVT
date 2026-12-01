from django import forms

from .models import Pagamento


class PagamentoForm(forms.ModelForm):
    class Meta:
        model = Pagamento
        fields = ('forma_pagamento',)

        widgets = {
            'forma_pagamento': forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['forma_pagamento'].choices = Pagamento.FormaPagamento.choices