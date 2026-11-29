
from decimal import Decimal

from django.db import models, transaction
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError

class Venda(models.Model):
    class Status(models.TextChoices):
        ABERTA = 'ABERTA', 'Aberta'
        FINALIZADA = 'FINALIZADA', 'Finalizada'
        CANCELADA = 'CANCELADA', 'Cancelada'

    comprador = models.ForeignKey(
        'compradores.Comprador',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    funcionario = models.ForeignKey(
        'funcionarios.Funcionario',
        on_delete=models.PROTECT
    )

    data_venda = models.DateTimeField(auto_now_add=True)

    valor_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)]
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ABERTA
    )

    def calcular_total(self):
        total = Decimal("0.00")

        for item in self.itens.all():
            total += item.calcular_subtotal()

        return total

    def _validar_finalizacao(self):
        if self.status != self.Status.ABERTA:
            raise ValidationError(
                "Somente vendas abertas podem ser finalizadas."
            )

        if not self.itens.exists():
            raise ValidationError(
                "A venda precisa possuir pelo menos um item."
            )

    @transaction.atomic
    def finalizar_venda(self):
        if self.pk is None:
            raise ValidationError("A venda precisa estar cadastrada para ser finalizada.")

        venda = type(self).objects.select_for_update().get(pk=self.pk)
        venda._validar_finalizacao()

        from estoques.models import Estoque
        from itens_venda.models import ItemVenda
        from pagamentos.models import Pagamento

        itens = list(
            ItemVenda.objects.filter(venda_id=venda.pk)
            .order_by("material_id", "pk")
        )
        total_calculado = venda.calcular_total()
        if total_calculado != venda.valor_total:
            raise ValidationError(
                "O total da venda não corresponde aos itens cadastrados."
            )

        pagamento_confirmado = Pagamento.objects.filter(
            venda_id=venda.pk,
            status=Pagamento.Status.CONFIRMADO,
            valor=venda.valor_total,
        ).exists()
        if not pagamento_confirmado:
            raise ValidationError(
                "A venda só pode ser finalizada após a confirmação do pagamento."
            )

        quantidades_por_material = {}
        for item in itens:
            quantidades_por_material[item.material_id] = (
                quantidades_por_material.get(item.material_id, 0) + item.quantidade
            )

        estoques = {
            estoque.material_id: estoque
            for estoque in Estoque.objects.select_for_update()
            .filter(material_id__in=sorted(quantidades_por_material))
            .order_by("material_id")
        }

        for material_id, quantidade in quantidades_por_material.items():
            estoque = estoques.get(material_id)
            if estoque is None:
                raise ValidationError(
                    f"Não há estoque cadastrado para o material {material_id}."
                )
            if estoque.quantidade < quantidade:
                raise ValidationError(
                    f"Estoque insuficiente para o material {material_id}."
                )

        for material_id, quantidade in quantidades_por_material.items():
            estoques[material_id].retirar_quantidade(quantidade)

        venda.status = self.Status.FINALIZADA
        venda.save(update_fields=["status"])
        self.status = venda.status
        return self

    @transaction.atomic
    def cancelar_venda(self):
        if self.pk is None:
            raise ValidationError("A venda precisa estar cadastrada para ser cancelada.")

        venda = type(self).objects.select_for_update().get(pk=self.pk)
        if venda.status != self.Status.ABERTA:
            raise ValidationError(
                "Somente vendas abertas podem ser canceladas."
            )

        from pagamentos.models import Pagamento

        if Pagamento.objects.filter(
            venda_id=venda.pk,
            status=Pagamento.Status.CONFIRMADO,
        ).exists():
            raise ValidationError(
                "Uma venda com pagamento confirmado não pode ser cancelada."
            )

        try:
            pagamento_pendente = Pagamento.objects.select_for_update().get(
                venda_id=venda.pk,
                status=Pagamento.Status.PENDENTE,
            )
        except Pagamento.DoesNotExist:
            pagamento_pendente = None

        if pagamento_pendente is not None:
            pagamento_pendente.status = Pagamento.Status.CANCELADO
            pagamento_pendente.save(update_fields=["status"])

        venda.status = self.Status.CANCELADA
        venda.save(update_fields=["status"])
        self.status = venda.status

    @transaction.atomic
    def atualizar_dados(self, comprador, funcionario):
        venda = Venda.objects.select_for_update().get(
            pk=self.pk
        )

        self.status = venda.status

        if self.status != self.Status.ABERTA:
            raise ValidationError(
                "Somente vendas abertas podem ser editadas."
            )

        if not funcionario.ativo:
            raise ValidationError(
                "O funcionário precisa estar ativo."
            )

        self.comprador = comprador
        self.funcionario = funcionario

        self.save(update_fields=[
            "comprador",
            "funcionario"
        ])

    class Meta:
        verbose_name = "Venda"
        verbose_name_plural = "Vendas"
        ordering = ["-data_venda"]

    def __str__(self):
        return f"Venda #{self.id}"
