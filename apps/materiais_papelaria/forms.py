from django import forms

from grupos_materiais.models import GrupoMaterial
from marcas.models import Marca
from .models import MaterialPapelaria


class MaterialPapelariaForm(forms.ModelForm):
    class Meta:
        model = MaterialPapelaria
        fields = '__all__'

        widgets = {
            'codigo_interno': forms.TextInput(
                attrs={
                    'placeholder': 'Ex.: MAT001'
                }
            ),

            'nome_comercial': forms.TextInput(
                attrs={
                    'placeholder': 'Informe o nome comercial'
                }
            ),

            'preco_venda': forms.NumberInput(
                attrs={
                    'placeholder': '0,00',
                    'inputmode': 'decimal'
                }
            ),

            'imagem_material': forms.FileInput(
                attrs={
                    'accept': 'image/*',
                    'data-material-image-input': ''
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['grupo'].queryset = (
            GrupoMaterial.objects.filter(ativo=True) |
            GrupoMaterial.objects.filter(pk=self.instance.grupo_id)
        )

        self.fields['marca'].queryset = (
            Marca.objects.filter(ativo=True) |
            Marca.objects.filter(pk=self.instance.marca_id)
        )

        self.fields['grupo'].empty_label = 'Selecione'
        self.fields['marca'].empty_label = 'Selecione'