from django import forms

from vendas.models import Venda

from .models import Pagamento


class PagamentoForm(forms.ModelForm):
    class Meta:
        model = Pagamento
        fields = ('venda', 'forma_pagamento', 'valor')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['venda'].queryset = (
            Venda.objects.filter(status=Venda.Status.ABERTA)
            .exclude(
                pagamento__status__in=[
                    Pagamento.Status.PENDENTE,
                    Pagamento.Status.CONFIRMADO,
                ]
            )
        )
