from django.contrib import admin
from .models import Document  # remove Page if it doesn’t exist

admin.site.register(Document)
