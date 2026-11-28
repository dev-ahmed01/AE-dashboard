"""Freeze editorial publication snapshots and backfill existing public pages.

Revision ID: 0007_editorial_publication
Revises: 0005_cms_defaults
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.orm import Session
from app import EditorialPage,ContentTemplate,_render_editorial

revision='0007_editorial_publication'
down_revision='0005_cms_defaults'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    columns={c['name'] for c in sa.inspect(bind).get_columns('editorial_pages')}
    for column in (sa.Column('published_html',sa.Text(),nullable=True),
                   sa.Column('published_version',sa.Integer(),nullable=True),
                   sa.Column('published_noindex',sa.Boolean(),nullable=True)):
        if column.name not in columns:
            op.add_column('editorial_pages',column)
    # The current ORM includes the later page-module classification.
    if 'page_module' not in columns:
        op.add_column('editorial_pages',sa.Column('page_module',sa.String(20),nullable=False,server_default='category'))
    with Session(bind=bind,join_transaction_mode='rollback_only') as db:
        pages=db.scalars(sa.select(EditorialPage).where(EditorialPage.published.is_(True),EditorialPage.archived.is_(False),EditorialPage.published_html.is_(None))).all()
        for page in pages:
            template=db.get(ContentTemplate,page.template_id)
            if template is None:
                raise RuntimeError('Published editorial page has no template')
            page.published_html=_render_editorial(template,page)
            page.published_version=page.edit_version
            page.published_noindex=page.noindex
        db.flush()

def downgrade():
    raise RuntimeError('Restore a verified backup before reverting publication snapshots.')
