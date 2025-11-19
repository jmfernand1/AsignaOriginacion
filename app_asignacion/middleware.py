from django.utils.deprecation import MiddlewareMixin
from django.views.decorators.csrf import csrf_exempt

class DisableCSRFForAPI(MiddlewareMixin):
    """
    Middleware para deshabilitar CSRF en las rutas de API
    """
    def process_request(self, request):
        if request.path.startswith('/api/'):
            setattr(request, '_dont_enforce_csrf_checks', True)
        return None

