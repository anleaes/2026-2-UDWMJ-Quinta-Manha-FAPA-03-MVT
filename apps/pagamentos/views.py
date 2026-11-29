from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render

from .forms import PagamentoForm


def adicionar_pagamento(request):
    template_name = 'pagamentos/adicionar_pagamento.html'
    form = PagamentoForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        pagamento = form.save(commit=False)
        try:
            pagamento.save()
        except ValidationError as erro:
            form.add_error(None, erro)
        else:
            return redirect('pagamentos:detalhar_pagamento', id_pagamento=pagamento.pk)

    context = {'form': form}
    return render(request, template_name, context)
