from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.utils import timezone


class Pagamento(models.Model):
    class FormaPagamento(models.TextChoices):
        DINHEIRO = 'DINHEIRO', 'Dinheiro'
        PIX = 'PIX', 'PIX'
        CARTAO_CREDITO = 'CARTAO_CREDITO', 'Cartão de crédito'
        CARTAO_DEBITO = 'CARTAO_DEBITO', 'Cartão de débito'

    class Status(models.TextChoices):
        PENDENTE = 'PENDENTE', 'Pendente'
        CONFIRMADO = 'CONFIRMADO', 'Confirmado'
        CANCELADO = 'CANCELADO', 'Cancelado'

    venda = models.OneToOneField(
        'vendas.Venda',
        on_delete=models.PROTECT,
        related_name='pagamento',
        verbose_name='Venda',
    )
    forma_pagamento = models.CharField(
        max_length=20,
        choices=FormaPagamento.choices,
        verbose_name='Forma de pagamento',
    )
    valor = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        verbose_name='Valor',
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDENTE,
        verbose_name='Status',
    )
    data_pagamento = models.DateTimeField(auto_now_add=True, verbose_name='Data do pagamento')

    def clean(self):
        super().clean()

        if self.status == self.Status.PENDENTE and self.venda_id:
            if self.venda.status != self.venda.Status.ABERTA:
                raise ValidationError({
                    'venda': 'Só é possível registrar pagamentos para vendas abertas.'
                })

        if self.venda_id and self.valor is not None:
            if self.valor != self.venda.valor_total:
                raise ValidationError({
                    'valor': 'O valor do pagamento deve corresponder ao total da venda.'
                })

    @transaction.atomic
    def registrar_pagamento(self):
        if self.pk is not None:
            raise ValidationError('Este pagamento já está cadastrado.')

        if self.status != self.Status.PENDENTE:
            raise ValidationError('Todo pagamento deve ser registrado como pendente.')

        from vendas.models import Venda

        try:
            self.venda = Venda.objects.select_for_update().get(pk=self.venda_id)
        except Venda.DoesNotExist as erro:
            raise ValidationError({'venda': 'Selecione uma venda cadastrada.'}) from erro

        if not self.venda.itens.exists():
            raise ValidationError('A venda precisa possuir pelo menos um item.')

        try:
            existente = type(self).objects.select_for_update().get(
                venda_id=self.venda_id
            )
        except type(self).DoesNotExist:
            existente = None

        if existente is not None:
            if existente.status != self.Status.CANCELADO:
                raise ValidationError({
                    'venda': 'Esta venda já possui um pagamento ativo.'
                })

            existente.venda = self.venda
            existente.forma_pagamento = self.forma_pagamento
            existente.valor = self.valor
            existente.status = self.Status.PENDENTE
            existente.data_pagamento = timezone.now()
            existente.full_clean()
            existente.save()

            return existente

        self.full_clean()
        self.save()

        return self

    def delete(self, *args, **kwargs):
        raise ValidationError('Pagamentos não podem ser excluídos; preserve o histórico.')

    @transaction.atomic
    def confirmar_pagamento(self):
        if self.pk is None:
            raise ValidationError('O pagamento precisa estar cadastrado para ser confirmado.')

        from vendas.models import Venda

        try:
            venda = Venda.objects.select_for_update().get(pk=self.venda_id)
            pagamento = type(self).objects.select_for_update().get(
                pk=self.pk,
                venda_id=venda.pk,
            )
        except (Venda.DoesNotExist, type(self).DoesNotExist) as erro:
            raise ValidationError('Pagamento ou venda não encontrados.') from erro

        if pagamento.status != self.Status.PENDENTE:
            raise ValidationError('Somente pagamentos pendentes podem ser confirmados.')
        if pagamento.valor <= 0:
            raise ValidationError('O valor do pagamento deve ser maior que zero.')

        if venda.status != Venda.Status.ABERTA:
            raise ValidationError('Não é possível confirmar pagamento de venda cancelada ou finalizada.')

        total_calculado = venda.calcular_total()
        if pagamento.valor != venda.valor_total or pagamento.valor != total_calculado:
            raise ValidationError('O valor do pagamento deve corresponder ao total atualizado da venda.')

        pagamento.status = self.Status.CONFIRMADO
        pagamento.save(update_fields=['status'])
        venda.finalizar_venda()

        self.status = pagamento.status
        return self

    @transaction.atomic
    def cancelar_pagamento(self):
        if self.pk is None:
            raise ValidationError('O pagamento precisa estar cadastrado para ser cancelado.')

        try:
            pagamento = type(self).objects.select_for_update().get(pk=self.pk)
        except type(self).DoesNotExist as erro:
            raise ValidationError('Pagamento não encontrado.') from erro

        if pagamento.status != self.Status.PENDENTE:
            raise ValidationError('Somente pagamentos pendentes podem ser cancelados.')

        pagamento.status = self.Status.CANCELADO
        pagamento.save(update_fields=['status'])
        self.status = pagamento.status
        return self

    class Meta:
        verbose_name = 'Pagamento'
        verbose_name_plural = 'Pagamentos'
        ordering = ['-data_pagamento']
        constraints = [
            # Impede pagamentos com valor zero ou negativo.
            models.CheckConstraint(
                condition=models.Q(valor__gt=0),
                name='pagamento_valor_positivo',
            ),
            # Permite somente as formas de pagamento definidas no model.
            models.CheckConstraint(
                condition=models.Q(
                    forma_pagamento__in=[
                        'DINHEIRO',
                        'PIX',
                        'CARTAO_CREDITO',
                        'CARTAO_DEBITO',
                    ]
                ),
                name='pagamento_forma_valida',
            ),
            # Impede o registro de status inválidos.
            models.CheckConstraint(
                condition=models.Q(
                    status__in=['PENDENTE', 'CONFIRMADO', 'CANCELADO']
                ),
                name='pagamento_status_valido',
            ),
        ]

    def __str__(self):
        return f'Pagamento #{self.pk} - Venda #{self.venda_id}'
