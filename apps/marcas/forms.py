from django import forms
from .models import Marca


class MarcaForm(forms.ModelForm):

    class Meta:
        model = Marca
        exclude = ()
        widgets = {
            'nome': forms.TextInput(
                attrs={
                    'placeholder': 'Informe o nome da marca'
                }
            ),

            'descricao': forms.Textarea(
                attrs={
                    'rows': 3,
                    'cols': 40,
                    'placeholder': 'Descreva a marca'
                }
            ),

            'pais_origem': forms.TextInput(
                attrs={
                    'placeholder': 'Ex.: Brasil'
                }
            )
        }

    def clean_nome(self):
        nome = self.cleaned_data['nome']

        if Marca.objects.filter(nome__iexact=nome).exclude(
            pk=self.instance.pk
        ).exists():
            raise forms.ValidationError(
                'Esta marca já está cadastrada.'
            )

        return nome