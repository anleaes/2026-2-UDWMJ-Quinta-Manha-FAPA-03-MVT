from django.shortcuts import render, redirect, get_object_or_404
from django.core.exceptions import ValidationError
from django.views.decorators.http import require_POST
from django.contrib import messages

from vendas.models import Venda
from .models import ItemVenda
from .forms import ItemVendaForm


def adicionar_item(request, id_venda):
    template_name = 'itens_venda/adicionar_item.html'

    venda = get_object_or_404(Venda, id=id_venda)

    if venda.status != Venda.Status.ABERTA:
        return redirect('vendas:detalhar_venda', id_venda)

    form = ItemVendaForm(request.POST if request.method == 'POST' else None, venda=venda)

    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.venda = venda

        try:
            item.adicionar_item()
            messages.success(request, 'Item adicionado com sucesso!')
            return redirect('vendas:detalhar_venda', id_venda)
        except ValidationError as erro:
            form.add_error(None, erro.messages)

    context = {
        'form': form,
        'venda': venda,
    }

    return render(request, template_name, context)


def listar_itens(request, id_venda):
    template_name = 'itens_venda/listar_itens.html'

    venda = get_object_or_404(Venda, id=id_venda)
    itens = venda.itens.all()

    context = {
        'venda': venda,
        'itens': itens,
    }

    return render(request, template_name, context)


def editar_item(request, id_venda, id_item):
    template_name = 'itens_venda/adicionar_item.html'

    venda = get_object_or_404(Venda, id=id_venda)
    item = get_object_or_404(ItemVenda, id=id_item, venda=venda)

    if venda.status != Venda.Status.ABERTA:
        return redirect('vendas:detalhar_venda', id_venda)

    form = ItemVendaForm(
        request.POST if request.method == 'POST' else None,
        instance=item
    )

    if request.method == 'POST' and form.is_valid():
        try:
            item.atualizar_dados(form.cleaned_data['quantidade'])
            messages.success(request, 'Item atualizado com sucesso!')
            return redirect('vendas:detalhar_venda', id_venda)
        except ValidationError as erro:
            form.add_error(None, erro.messages)

    context = {
        'form': form,
        'venda': venda,
        'item': item,
    }

    return render(request, template_name, context)


@require_POST
def remover_item(request, id_venda, id_item):
    venda = get_object_or_404(Venda, id=id_venda)
    item = get_object_or_404(ItemVenda, id=id_item, venda=venda)

    try:
        item.remover_item()
    except ValidationError as erro:
        template_name = 'vendas/detalhar_venda.html'

        context = {
            'venda': venda,
            'itens': venda.itens.all(),
            'erro': erro.messages[0],
        }

        return render(request, template_name, context)

    messages.success(request, 'Item removido com sucesso!')
    return redirect('vendas:detalhar_venda', id_venda)