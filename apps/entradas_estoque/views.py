from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from .forms import EntradaEstoqueForm
from .models import EntradaEstoque


def adicionar_entrada(request):
    template_name = 'entradas_estoque/adicionar_entrada.html'

    if request.method == 'POST':
        form = EntradaEstoqueForm(request.POST)

        if form.is_valid():
            try:
                entrada = form.save(commit=False)
                entrada.registrar_entrada()

                messages.success(request, 'Entrada de estoque registrada com sucesso.')
                return redirect('entradas_estoque:listar_entradas')
            except ValidationError as erro:
                form.add_error(None, erro)
    else:
        form = EntradaEstoqueForm()

    context = {
        'form': form,
    }

    return render(request, template_name, context)


def listar_entradas(request):
    template_name = 'entradas_estoque/listar_entradas.html'
    entradas = EntradaEstoque.objects.select_related(
        'fornecedor',
        'material',
        'funcionario',
    ).all()

    context = {
        'entradas': entradas,
    }

    return render(request, template_name, context)


def consultar_entrada(request, id_entrada):
    template_name = 'entradas_estoque/consultar_entrada.html'
    entrada = get_object_or_404(
        EntradaEstoque.objects.select_related(
            'fornecedor',
            'material',
            'funcionario',
        ),
        id=id_entrada,
    )

    context = {
        'entrada': entrada,
    }

    return render(request, template_name, context)
