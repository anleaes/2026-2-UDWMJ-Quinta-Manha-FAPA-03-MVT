from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import Fornecedor
from .forms import FornecedorForm
from django.db.models.deletion import ProtectedError
from django.contrib import messages


def adicionar_fornecedor(request):
    template_name = 'fornecedores/adicionar_fornecedor.html'
    context = {}

    if request.method == 'POST':
        form = FornecedorForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Fornecedor cadastrado com sucesso!')
            return redirect('fornecedores:listar_fornecedores')
    else:
        form = FornecedorForm()

    context['form'] = form
    return render(request, template_name, context)


def listar_fornecedores(request):
    template_name = 'fornecedores/listar_fornecedores.html'
    fornecedores = Fornecedor.objects.all()

    context = {
        'fornecedores': fornecedores
    }

    return render(request, template_name, context)


def editar_fornecedor(request, id_fornecedor):
    template_name = 'fornecedores/adicionar_fornecedor.html'
    context = {}

    fornecedor = get_object_or_404(Fornecedor, id=id_fornecedor)

    if request.method == 'POST':
        form = FornecedorForm(request.POST, instance=fornecedor)

        if form.is_valid():
            form.save()
            messages.success(request, 'Fornecedor atualizado com sucesso!')
            return redirect('fornecedores:listar_fornecedores')
    else:
        form = FornecedorForm(instance=fornecedor)

    context['form'] = form
    return render(request, template_name, context)


@require_POST
def excluir_fornecedor(request, id_fornecedor):
    fornecedor = get_object_or_404(Fornecedor, id=id_fornecedor)

    try:
        fornecedor.delete()
    except ProtectedError:
        template_name = 'fornecedores/listar_fornecedores.html'

        context = {
            'fornecedores': Fornecedor.objects.all(),
            'erro': 'Não é possível excluir um fornecedor que possui registros associados.',
        }

        return render(request, template_name, context)

    messages.success(request, 'Fornecedor excluído com sucesso!')

    return redirect('fornecedores:listar_fornecedores')
