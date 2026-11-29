
from django.db import models, transaction
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError

from estoques.models import Estoque
from vendas.models import Venda


class ItemVenda(models.Model):
    venda = models.ForeignKey(
        'vendas.Venda',
        on_delete=models.CASCADE,
        related_name='itens'
    )

    material = models.ForeignKey(
        'materiais_papelaria.MaterialPapelaria',
        on_delete=models.PROTECT,
        related_name='itens_venda'
    )

    quantidade = models.PositiveIntegerField(
        validators=[MinValueValidator(1)]
    )

    preco_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )

    def calcular_subtotal(self):
        return self.quantidade * self.preco_unitario

    def _validar_venda_aberta(self):
        self.venda = Venda.objects.select_for_update().get(
            pk=self.venda_id
        )

        if self.venda.status != self.venda.Status.ABERTA:
            raise ValidationError(
                "Somente vendas abertas podem ter seus itens alterados."
            )

    def _validar_material_ativo(self):
        if not self.material.ativo:
            raise ValidationError(
                "O material precisa estar ativo."
            )

    def _validar_pagamento_pendente(self):
        from pagamentos.models import Pagamento

        if Pagamento.objects.filter(
            venda_id=self.venda_id,
            status=Pagamento.Status.PENDENTE,
        ).exists():
            raise ValidationError(
                "Os itens não podem ser alterados enquanto houver um pagamento pendente."
            )

    def _validar_estoque(self):
        try:
            estoque = Estoque.objects.get(
                material_id=self.material_id
            )
        except Estoque.DoesNotExist:
            raise ValidationError(
                "O material não possui estoque cadastrado."
            )

        if self.quantidade > estoque.quantidade:
            raise ValidationError(
                f"Estoque insuficiente. "
                f"Saldo disponível: {estoque.quantidade}."
            )

    def _atualizar_total_venda(self):
        self.venda.valor_total = self.venda.calcular_total()
        self.venda.save(update_fields=["valor_total"])

    @transaction.atomic
    def adicionar_item(self):
        if self.pk is not None:
            raise ValidationError(
                "Este item ja esta cadastrado."
            )

        self._validar_venda_aberta()
        self._validar_pagamento_pendente()
        self._validar_material_ativo()

        if self.venda.itens.filter(
            material_id=self.material_id
        ).exists():
            raise ValidationError(
                "Este material já está na venda. "
                "Edite a quantidade do item existente."
            )

        self.preco_unitario = self.material.preco_venda

        self.full_clean()
        self._validar_estoque()
        self.save()

        self._atualizar_total_venda()

    @transaction.atomic
    def atualizar_dados(self, quantidade):
        if self.pk is None:
            raise ValidationError(
                "O item precisa estar cadastrado."
            )

        self._validar_venda_aberta()
        self._validar_pagamento_pendente()

        self.quantidade = quantidade

        self.full_clean()
        self._validar_estoque()
        self.save(update_fields=["quantidade"])

        self._atualizar_total_venda()

    @transaction.atomic
    def remover_item(self):
        if self.pk is None:
            raise ValidationError(
                "O item precisa estar cadastrado."
            )

        self._validar_venda_aberta()
        self._validar_pagamento_pendente()

        self.delete()

        self._atualizar_total_venda()

    class Meta:
        verbose_name = "Item de Venda"
        verbose_name_plural = "Itens de Venda"
        ordering = ["id"]

        constraints = [
            models.UniqueConstraint(
                fields=["venda", "material"],
                name="uq_item_venda_material"
            )
        ]

    def __str__(self):
        return f"{self.material} - Venda #{self.venda_id}"
