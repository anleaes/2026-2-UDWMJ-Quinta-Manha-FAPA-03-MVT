from django.urls import path

from . import views

app_name = 'pagamentos'

urlpatterns = [
    path('cadastrar/<int:id_venda>/', views.adicionar_pagamento, name='adicionar_pagamento'),
    path('listar/', views.listar_pagamentos, name='listar_pagamentos'),
    path('detalhar/<int:id_pagamento>/', views.detalhar_pagamento, name='detalhar_pagamento'),
    path('confirmar/<int:id_pagamento>/', views.confirmar_pagamento, name='confirmar_pagamento'),
    path('cancelar/<int:id_pagamento>/', views.cancelar_pagamento, name='cancelar_pagamento'),
]
