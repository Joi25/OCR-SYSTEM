# documents/models.py
from django.db import models

class Document(models.Model):
    title = models.CharField(max_length=255)
    file = models.FileField(upload_to='pdfs/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        # Auto-set title from filename if not provided
        if not self.title and self.file:
            self.title = self.file.name
        super().save(*args, **kwargs)

class Page(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="pages")
    page_number = models.IntegerField()
    text = models.TextField()

    class Meta:
        ordering = ['page_number']

    def __str__(self):
        return f"{self.document.title} - Page {self.page_number}"