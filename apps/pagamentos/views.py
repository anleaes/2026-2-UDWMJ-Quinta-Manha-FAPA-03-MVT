from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.contrib import messages

from vendas.models import Venda

from .forms import PagamentoForm
from .models import Pagamento


def adicionar_pagamento(request, id_venda):
    template_name = 'pagamentos/adicionar_pagamento.html'
    venda = get_object_or_404(Venda, pk=id_venda)
    form = PagamentoForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        pagamento = form.save(commit=False)
        pagamento.venda = venda
        pagamento.valor = venda.valor_total
        try:
            pagamento = pagamento.registrar_pagamento()
        except ValidationError as erro:
            form.add_error(None, erro.messages)
        else:
            messages.success(request, 'Pagamento registrado com sucesso!')
            return redirect('pagamentos:detalhar_pagamento', id_pagamento=pagamento.pk)

    context = {'form': form, 'venda': venda}
    return render(request, template_name, context)


def listar_pagamentos(request):
    template_name = 'pagamentos/listar_pagamentos.html'
    pagamentos = Pagamento.objects.select_related('venda')
    context = {'pagamentos': pagamentos}
    return render(request, template_name, context)


def detalhar_pagamento(request, id_pagamento, erro=None):
    template_name = 'pagamentos/detalhar_pagamento.html'
    pagamento = get_object_or_404(
        Pagamento.objects.select_related('venda'),
        pk=id_pagamento,
    )
    context = {'pagamento': pagamento, 'erro': erro}
    return render(request, template_name, context)


@require_POST
def confirmar_pagamento(request, id_pagamento):
    pagamento = get_object_or_404(Pagamento, pk=id_pagamento)
    try:
        pagamento.confirmar_pagamento()
    except ValidationError as erro:
        return detalhar_pagamento(request, id_pagamento, erro.messages[0])

    messages.success(request, 'Pagamento confirmado e venda finalizada com sucesso!')
    return redirect('vendas:detalhar_venda', id_venda=pagamento.venda_id)


@require_POST
def cancelar_pagamento(request, id_pagamento):
    pagamento = get_object_or_404(Pagamento, pk=id_pagamento)
    try:
        pagamento.cancelar_pagamento()
    except ValidationError as erro:
        return detalhar_pagamento(request, id_pagamento, erro.messages[0])

    messages.success(request, 'Pagamento cancelado com sucesso!')
    return redirect('vendas:detalhar_venda', id_venda=pagamento.venda_id)
