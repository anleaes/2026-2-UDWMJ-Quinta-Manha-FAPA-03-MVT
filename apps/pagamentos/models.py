from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction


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

    objects = models.Manager()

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

    def save(self, *args, **kwargs):
        if self._state.adding:
            if self.status != self.Status.PENDENTE:
                raise ValidationError('Todo pagamento deve ser registrado como pendente.')

            from vendas.models import Venda

            with transaction.atomic():
                existente = (
                    type(self).objects.select_for_update()
                    .filter(venda_id=self.venda_id)
                    .first()
                )
                if existente is not None:
                    if existente.status != self.Status.CANCELADO:
                        raise ValidationError({
                            'venda': 'Esta venda já possui um pagamento ativo.'
                        })

                    existente.forma_pagamento = self.forma_pagamento
                    existente.valor = self.valor
                    existente.status = self.Status.PENDENTE
                    existente.full_clean()
                    models.Model.save(existente)
                    self.pk = existente.pk
                    self.status = existente.status
                    self.data_pagamento = existente.data_pagamento
                    self._state.adding = False
                    return existente.pk

                try:
                    self.venda = Venda.objects.select_for_update().get(pk=self.venda_id)
                except Venda.DoesNotExist as erro:
                    raise ValidationError({'venda': 'Selecione uma venda cadastrada.'}) from erro

                self.full_clean()
                return super().save(*args, **kwargs)
        else:
            try:
                with transaction.atomic():
                    pagamento_atual = type(self).objects.select_for_update().get(pk=self.pk)
                    if pagamento_atual.status in (
                        self.Status.CONFIRMADO,
                        self.Status.CANCELADO,
                    ):
                        raise ValidationError(
                            'Pagamentos confirmados ou cancelados não podem ser alterados.'
                        )
                    if self.status != pagamento_atual.status:
                        raise ValidationError(
                            'O status só pode ser alterado pelos métodos do pagamento.'
                        )

                    from vendas.models import Venda

                    self.venda = Venda.objects.select_for_update().get(pk=self.venda_id)
                    self.full_clean()
                    return super().save(*args, **kwargs)
            except type(self).DoesNotExist as erro:
                raise ValidationError('Pagamento não encontrado.') from erro

    def delete(self, *args, **kwargs):
        raise ValidationError('Pagamentos não podem ser excluídos; preserve o histórico.')

    @transaction.atomic
    def confirmar_pagamento(self):
        if self.pk is None:
            raise ValidationError('O pagamento precisa estar cadastrado para ser confirmado.')

        try:
            pagamento = type(self).objects.select_for_update().get(pk=self.pk)
        except type(self).DoesNotExist as erro:
            raise ValidationError('Pagamento não encontrado.') from erro

        if pagamento.status != self.Status.PENDENTE:
            raise ValidationError('Somente pagamentos pendentes podem ser confirmados.')
        if pagamento.valor <= 0:
            raise ValidationError('O valor do pagamento deve ser maior que zero.')

        from vendas.models import Venda

        venda = Venda.objects.select_for_update().get(pk=pagamento.venda_id)
        if venda.status != Venda.Status.ABERTA:
            raise ValidationError('Não é possível confirmar pagamento de venda cancelada ou finalizada.')

        total_calculado = venda.calcular_total()
        if pagamento.valor != venda.valor_total or pagamento.valor != total_calculado:
            raise ValidationError('O valor do pagamento deve corresponder ao total atualizado da venda.')

        pagamento.status = self.Status.CONFIRMADO
        models.Model.save(pagamento, update_fields=['status'])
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
        models.Model.save(pagamento, update_fields=['status'])
        self.status = pagamento.status
        return self

    class Meta:
        verbose_name = 'Pagamento'
        verbose_name_plural = 'Pagamentos'
        ordering = ['-data_pagamento']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(valor__gt=0),
                name='pagamento_valor_positivo',
            ),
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
            models.CheckConstraint(
                condition=models.Q(
                    status__in=['PENDENTE', 'CONFIRMADO', 'CANCELADO']
                ),
                name='pagamento_status_valido',
            ),
        ]

    def __str__(self):
        return f'Pagamento #{self.pk} - Venda #{self.venda_id}'
