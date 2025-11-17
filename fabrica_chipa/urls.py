from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', include('core.urls')),
    path('materias-primas/', include('materias_primas.urls')),
    path('productos/', include('productos.urls')),
    path('produccion/', include('produccion.urls')),
    path('logistica/', include('logistica.urls')),
    path('ia/', include('ia.urls')),
    path('sucursales/', include('sucursales.urls')),

    # 🔹 rutas de login/logout/password reset, etc.
    path('accounts/', include('django.contrib.auth.urls')),
]
