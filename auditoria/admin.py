from django.contrib import admin

from auditoria.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('fecha', 'metodo', 'path', 'usuario', 'status_code', 'duracion_ms')
    list_filter = ('metodo', 'status_code')
    search_fields = ('path', 'usuario__email')
    date_hierarchy = 'fecha'
    ordering = ('-fecha',)
    readonly_fields = [f.name for f in AuditLog._meta.fields]

    def has_add_permission(self, request):
        return False  # los registros solo se crean desde el middleware

    def has_change_permission(self, request, obj=None):
        return False  # es un log, no debe editarse
