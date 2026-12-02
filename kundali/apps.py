import os
from django.apps import AppConfig


class KundaliConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'kundali'

    def ready(self):
        # Django च्या double-reload मुळे शेड्युलर दोनदा सुरू होऊ नये म्हणून
        if os.environ.get('RUN_MAIN') == 'true':
            from .scheduler import start_scheduler
            start_scheduler()