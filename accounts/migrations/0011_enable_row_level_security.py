from django.db import migrations


ENABLE_RLS = """
DO $$
DECLARE
    item record;
BEGIN
    FOR item IN
        SELECT schemaname, tablename
        FROM pg_tables
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format(
            'ALTER TABLE %I.%I ENABLE ROW LEVEL SECURITY',
            item.schemaname,
            item.tablename
        );
    END LOOP;
END
$$;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0010_alter_emaildelivery_status"),
    ]

    operations = [
        migrations.RunSQL(ENABLE_RLS, reverse_sql=migrations.RunSQL.noop),
    ]
