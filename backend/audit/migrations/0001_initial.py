# Hand-written to keep the migration identical on SQLite and PostgreSQL.
import django.utils.timezone
from django.db import migrations, models



class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name="AuditRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("at", models.DateTimeField(default=django.utils.timezone.now)),
                ("actor_id", models.BigIntegerField(blank=True, null=True)),
                ("actor_username", models.CharField(blank=True, max_length=150)),
                ("action", models.CharField(max_length=64)),
                ("object_type", models.CharField(blank=True, max_length=64)),
                ("object_id", models.CharField(blank=True, max_length=64)),
                ("ip", models.GenericIPAddressField(blank=True, null=True)),
                ("user_agent", models.CharField(blank=True, max_length=256)),
                ("details", models.JSONField(blank=True, default=dict)),
            ],
            options={"db_table": "audit_records", "ordering": ["-at", "-id"]},
        ),
        migrations.AddIndex(model_name="auditrecord", index=models.Index(fields=["at"], name="audit_at_idx")),
        migrations.AddIndex(model_name="auditrecord", index=models.Index(fields=["actor_id", "at"], name="audit_actor_at_idx")),
        migrations.AddIndex(model_name="auditrecord", index=models.Index(fields=["action", "at"], name="audit_action_at_idx")),
    ]
