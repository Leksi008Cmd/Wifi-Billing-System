from django.apps import AppConfig


class NetworkingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'networking'
    
    def ready(self):
        """Import signals when app is ready"""
        try:
            from . import signals
        except ImportError:
            pass
