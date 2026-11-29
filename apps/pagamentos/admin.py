from django.contrib import admin

from .models import Pagamento


@admin.register(Pagamento)
class PagamentoAdmin(admin.ModelAdmin):
    list_display = ('id', 'venda', 'forma_pagamento', 'valor', 'status', 'data_pagamento')
    list_filter = ('forma_pagamento', 'status')
    readonly_fields = ('status', 'data_pagamento')

    def has_delete_permission(self, request, obj=None):
        return False
