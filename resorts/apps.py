from django.apps import AppConfig

class ResortsConfig(AppConfig):
    default_auto_field='django.db.models.BigAutoField'
    name='resorts'
    def ready(self):
        from . import account_signals
