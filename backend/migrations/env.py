import os
import sys
from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

config = context.config

# Permite sobreescribir la URL hardcodeada de alembic.ini con la variable de
# entorno DATABASE_URL (usada por el resto de la app via app.core.config).
# Necesario para apuntar `alembic upgrade head` a la base de datos efímera de
# CI (ver .github/workflows/ci.yml, job backend-migration-test) sin tocar
# alembic.ini. Si DATABASE_URL no está seteada, se mantiene el valor de
# alembic.ini (comportamiento local sin cambios).
_database_url = os.environ.get("DATABASE_URL")
if _database_url:
    config.set_main_option("sqlalchemy.url", _database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

from app.core.database import Base
# Importa app.models (el paquete, no los submódulos sueltos) para que TODOS los
# modelos registrados en app/models/__init__.py queden en Base.metadata antes de
# que Alembic compare target_metadata contra la base de datos. El import previo
# (user, raw_item, event, alert, audit_log, cop, sitrep, file) omitía
# c2_graph.py y external_event.py, dejando esas tablas invisibles para
# autogenerate aunque sí las crea `Base.metadata.create_all()` en app/main.py.
import app.models  # noqa: F401

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
