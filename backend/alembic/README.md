# Migrazioni Alembic

Questa directory contiene gli script di migrazione generati da Alembic.

## Nota importante

In sviluppo locale il backend crea lo schema automaticamente all'avvio
tramite ``app/db/session.init_db()`` (``Base.metadata.create_all``).
Alembic e' mantenuto per gestire le migrazioni evolutive in produzione.

Per creare una nuova migrazione (se alembic e' installato):

    alembic revision --autogenerate -m "descrizione modifiche"

Per applicare le migrazioni:

    alembic upgrade head
