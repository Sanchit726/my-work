from django.db import models
import uuid

class Brand(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, db_column='id')
    brand_name = models.CharField(max_length=100)
    brand_image = models.ImageField(upload_to='brand_images/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'Brand_app_brand'

    def __str__(self):
        return self.brand_name