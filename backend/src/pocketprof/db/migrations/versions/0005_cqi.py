"""assessments, question maps, responses and CQI reports (M6, FR-12, FR-13)

Revision ID: 0005_cqi
Revises: 0004_style
Create Date: 2026-12-06
"""
import sqlalchemy as sa
from alembic import op

revision = '0005_cqi'
down_revision = '0004_style'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('assessments',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('course_id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=200), nullable=False),
    sa.Column('held_on', sa.Date(), nullable=True),
    sa.Column('created_by', sa.Integer(), nullable=True),
    sa.Column('source_filename', sa.String(length=255), nullable=False),
    sa.Column('file_hash', sa.String(length=64), nullable=False),
    sa.Column('n_students', sa.Integer(), nullable=False),
    sa.Column('n_questions', sa.Integer(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['course_id'], ['courses.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_assessments_course_id', 'assessments', ['course_id'])
    op.create_table('assessment_questions',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('assessment_id', sa.Integer(), nullable=False),
    sa.Column('question_no', sa.Integer(), nullable=False),
    sa.Column('max_marks', sa.Float(), nullable=False),
    sa.Column('topic', sa.String(length=200), nullable=False),
    sa.Column('clo_id', sa.Integer(), nullable=False),
    sa.CheckConstraint('max_marks > 0', name='ck_aq_max_marks'),
    sa.ForeignKeyConstraint(['assessment_id'], ['assessments.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['clo_id'], ['clos.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('assessment_id', 'question_no')
    )
    op.create_index('ix_assessment_questions_assessment_id', 'assessment_questions', ['assessment_id'])
    op.create_table('assessment_responses',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('assessment_id', sa.Integer(), nullable=False),
    sa.Column('student_ref', sa.String(length=16), nullable=False),
    sa.Column('question_no', sa.Integer(), nullable=False),
    sa.Column('obtained', sa.Float(), nullable=False),
    sa.CheckConstraint('obtained >= 0', name='ck_ar_obtained'),
    sa.ForeignKeyConstraint(['assessment_id'], ['assessments.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('assessment_id', 'student_ref', 'question_no')
    )
    op.create_index('ix_assessment_responses_assessment_id', 'assessment_responses', ['assessment_id'])
    op.create_table('cqi_reports',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('assessment_id', sa.Integer(), nullable=False),
    sa.Column('figures', sa.JSON(), nullable=False),
    sa.Column('narrative', sa.Text(), nullable=True),
    sa.Column('narrative_status', sa.String(length=16), nullable=False),
    sa.Column('guard_detail', sa.String(length=500), nullable=True),
    sa.Column('corrective_action', sa.Text(), nullable=True),
    sa.Column('model', sa.String(length=160), nullable=True),
    sa.Column('config_hash', sa.String(length=64), nullable=True),
    sa.Column('prompt_version', sa.String(length=32), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('(CURRENT_TIMESTAMP)'), nullable=False),
    sa.ForeignKeyConstraint(['assessment_id'], ['assessments.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('assessment_id')
    )


def downgrade() -> None:
    op.drop_table('cqi_reports')
    op.drop_index('ix_assessment_responses_assessment_id', table_name='assessment_responses')
    op.drop_table('assessment_responses')
    op.drop_index('ix_assessment_questions_assessment_id', table_name='assessment_questions')
    op.drop_table('assessment_questions')
    op.drop_index('ix_assessments_course_id', table_name='assessments')
    op.drop_table('assessments')
