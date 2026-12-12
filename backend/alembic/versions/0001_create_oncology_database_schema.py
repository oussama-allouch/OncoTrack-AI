"""Create oncology database schema

Revision ID: 0001
Create Date: 2026-12-12 13:26:31.920621
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "benchmark_results",
        sa.Column("dataset_version", sa.String(length=80), nullable=False),
        sa.Column("split", sa.String(length=15), nullable=False),
        sa.Column("method", sa.String(length=20), nullable=False),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "configuration", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "jsonb_typeof(metrics) = 'object'",
            name=op.f("ck_benchmark_results_metrics_object"),
        ),
        sa.CheckConstraint(
            "method IN ('regex', 'ner', 'llm', 'llm_rag')",
            name=op.f("ck_benchmark_results_method"),
        ),
        sa.CheckConstraint(
            "split IN ('train', 'validation', 'test')",
            name=op.f("ck_benchmark_results_split"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_benchmark_results")),
    )
    op.create_index(
        "ix_benchmarks_dataset_split_method",
        "benchmark_results",
        ["dataset_version", "split", "method"],
        unique=False,
    )
    op.create_table(
        "knowledge_sources",
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("version", sa.String(length=80), nullable=False),
        sa.Column("publication_date", sa.Date(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_knowledge_sources")),
        sa.UniqueConstraint(
            "url", "version", name=op.f("uq_knowledge_sources_url_version")
        ),
    )
    op.create_table(
        "patients",
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("cancer_context", sa.String(length=80), nullable=True),
        sa.Column(
            "is_synthetic",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_patients")),
        sa.UniqueConstraint("code", name=op.f("uq_patients_code")),
    )
    op.create_table(
        "users",
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "role", sa.String(length=20), server_default="reviewer", nullable=False
        ),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("role IN ('admin', 'reviewer')", name=op.f("ck_users_role")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("username", name=op.f("uq_users_username")),
    )
    op.create_table(
        "audit_logs",
        sa.Column("actor_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=60), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_key", sa.String(length=160), nullable=False),
        sa.Column(
            "details",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
            name=op.f("fk_audit_logs_actor_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_audit_logs")),
    )
    op.create_index(
        op.f("ix_audit_logs_actor_user_id"),
        "audit_logs",
        ["actor_user_id"],
        unique=False,
    )
    op.create_index(
        "ix_audit_logs_entity_date",
        "audit_logs",
        ["entity_type", "entity_key", "created_at"],
        unique=False,
    )
    op.create_table(
        "examinations",
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=False),
        sa.Column("modality", sa.String(length=20), nullable=False),
        sa.Column(
            "slice_thickness_mm", sa.Numeric(precision=6, scale=2), nullable=True
        ),
        sa.Column(
            "is_baseline", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "slice_thickness_mm > 0",
            name=op.f("ck_examinations_positive_slice_thickness"),
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["patients.id"],
            name=op.f("fk_examinations_patient_id_patients"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_examinations")),
        sa.UniqueConstraint("code", name=op.f("uq_examinations_code")),
        sa.UniqueConstraint(
            "patient_id", "id", name=op.f("uq_examinations_patient_id_id")
        ),
    )
    op.create_index(
        "ix_examinations_patient_date",
        "examinations",
        ["patient_id", "exam_date"],
        unique=False,
    )
    op.create_index(
        "uq_examinations_patient_baseline",
        "examinations",
        ["patient_id"],
        unique=True,
        postgresql_where=sa.text("is_baseline"),
    )
    op.create_table(
        "lesions",
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("first_examination_id", sa.Integer(), nullable=False),
        sa.Column("organ", sa.String(length=40), nullable=False),
        sa.Column("location", sa.Text(), nullable=True),
        sa.Column(
            "selected_role",
            sa.String(length=20),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("selected_by_id", sa.Integer(), nullable=True),
        sa.Column("selected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(selected_role = 'unknown' AND selected_by_id IS NULL AND selected_at IS NULL) OR (selected_role <> 'unknown' AND selected_by_id IS NOT NULL AND selected_at IS NOT NULL)",
            name=op.f("ck_lesions_selection_requires_reviewer"),
        ),
        sa.CheckConstraint(
            "selected_role IN ('unknown', 'target', 'non_target')",
            name=op.f("ck_lesions_selected_role"),
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "first_examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_lesions_first_exam",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"], ["patients.id"], name=op.f("fk_lesions_patient_id_patients")
        ),
        sa.ForeignKeyConstraint(
            ["selected_by_id"],
            ["users.id"],
            name=op.f("fk_lesions_selected_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lesions")),
        sa.UniqueConstraint("code", name=op.f("uq_lesions_code")),
        sa.UniqueConstraint("patient_id", "id", name=op.f("uq_lesions_patient_id_id")),
    )
    op.create_index(
        "ix_lesions_first_exam",
        "lesions",
        ["patient_id", "first_examination_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_lesions_selected_by_id"), "lesions", ["selected_by_id"], unique=False
    )
    op.create_table(
        "medical_documents",
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("examination_id", sa.Integer(), nullable=False),
        sa.Column("filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.Text(), nullable=False),
        sa.Column("format", sa.String(length=20), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column(
            "processing_status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("synthetic_reference_text", sa.Text(), nullable=True),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "format IN ('txt', 'digital_pdf', 'scanned_pdf')",
            name=op.f("ck_medical_documents_format"),
        ),
        sa.CheckConstraint(
            "processing_status IN ('pending', 'processed', 'failed')",
            name=op.f("ck_medical_documents_processing_status"),
        ),
        sa.CheckConstraint(
            "char_length(sha256) = 64", name=op.f("ck_medical_documents_sha256_length")
        ),
        sa.CheckConstraint(
            "size_bytes > 0", name=op.f("ck_medical_documents_positive_size")
        ),
        sa.ForeignKeyConstraint(
            ["examination_id"],
            ["examinations.id"],
            name=op.f("fk_medical_documents_examination_id_examinations"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_medical_documents")),
        sa.UniqueConstraint("code", name=op.f("uq_medical_documents_code")),
        sa.UniqueConstraint(
            "examination_id", "id", name=op.f("uq_medical_documents_examination_id_id")
        ),
    )
    op.create_table(
        "recist_assessments",
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("examination_id", sa.Integer(), nullable=False),
        sa.Column("baseline_examination_id", sa.Integer(), nullable=True),
        sa.Column("nadir_examination_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=2), nullable=False),
        sa.Column("baseline_sum_mm", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column("nadir_sum_mm", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column("current_sum_mm", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column(
            "explanation", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "review_status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "category IN ('CR', 'PR', 'SD', 'PD', 'NE')",
            name=op.f("ck_recist_assessments_target_category"),
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'validated', 'rejected')",
            name=op.f("ck_recist_assessments_review_status"),
        ),
        sa.CheckConstraint(
            "baseline_sum_mm >= 0 AND nadir_sum_mm >= 0 AND current_sum_mm >= 0",
            name=op.f("ck_recist_assessments_non_negative_sums"),
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "baseline_examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_recist_baseline_exam",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_recist_current_exam",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "nadir_examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_recist_nadir_exam",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recist_assessments")),
        sa.UniqueConstraint(
            "examination_id", "id", name=op.f("uq_recist_assessments_examination_id_id")
        ),
    )
    op.create_index(
        "ix_recist_assessments_baseline_exam",
        "recist_assessments",
        ["patient_id", "baseline_examination_id"],
        unique=False,
    )
    op.create_index(
        "ix_recist_assessments_nadir_exam",
        "recist_assessments",
        ["patient_id", "nadir_examination_id"],
        unique=False,
    )
    op.create_index(
        "ix_recist_assessments_patient_exam",
        "recist_assessments",
        ["patient_id", "examination_id"],
        unique=False,
    )
    op.create_table(
        "extraction_runs",
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("method", sa.String(length=20), nullable=False),
        sa.Column(
            "status", sa.String(length=20), server_default="pending", nullable=False
        ),
        sa.Column("model_name", sa.String(length=200), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "result",
            postgresql.JSONB(none_as_null=True, astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "method IN ('regex', 'ner', 'llm', 'llm_rag')",
            name=op.f("ck_extraction_runs_method"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'succeeded', 'failed')",
            name=op.f("ck_extraction_runs_status"),
        ),
        sa.CheckConstraint(
            "finished_at >= started_at",
            name=op.f("ck_extraction_runs_timestamps_in_order"),
        ),
        sa.ForeignKeyConstraint(
            ["document_id"],
            ["medical_documents.id"],
            name=op.f("fk_extraction_runs_document_id_medical_documents"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extraction_runs")),
    )
    op.create_index(
        op.f("ix_extraction_runs_document_id"),
        "extraction_runs",
        ["document_id"],
        unique=False,
    )
    op.create_table(
        "generated_reports",
        sa.Column("examination_id", sa.Integer(), nullable=False),
        sa.Column("assessment_id", sa.Integer(), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("pdf_storage_key", sa.Text(), nullable=True),
        sa.Column(
            "review_status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("reviewed_by_id", sa.Integer(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "review_status = 'pending' OR (reviewed_by_id IS NOT NULL AND reviewed_at IS NOT NULL)",
            name=op.f("ck_generated_reports_decision_requires_reviewer"),
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'approved', 'rejected')",
            name=op.f("ck_generated_reports_review_status"),
        ),
        sa.ForeignKeyConstraint(
            ["examination_id", "assessment_id"],
            ["recist_assessments.examination_id", "recist_assessments.id"],
            name="fk_reports_assessment_exam",
        ),
        sa.ForeignKeyConstraint(
            ["examination_id"],
            ["examinations.id"],
            name=op.f("fk_generated_reports_examination_id_examinations"),
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by_id"],
            ["users.id"],
            name=op.f("fk_generated_reports_reviewed_by_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_generated_reports")),
    )
    op.create_index(
        "ix_generated_reports_exam_assessment",
        "generated_reports",
        ["examination_id", "assessment_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_generated_reports_reviewed_by_id"),
        "generated_reports",
        ["reviewed_by_id"],
        unique=False,
    )
    op.create_table(
        "lesion_measurements",
        sa.Column("patient_id", sa.Integer(), nullable=False),
        sa.Column("lesion_id", sa.Integer(), nullable=False),
        sa.Column("examination_id", sa.Integer(), nullable=False),
        sa.Column("document_id", sa.Integer(), nullable=False),
        sa.Column("presence", sa.String(length=20), nullable=False),
        sa.Column(
            "reported_role",
            sa.String(length=20),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("current_size_mm", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column("previous_size_mm", sa.Numeric(precision=12, scale=4), nullable=True),
        sa.Column(
            "current_axis",
            sa.String(length=10),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column(
            "previous_axis",
            sa.String(length=10),
            server_default="unknown",
            nullable=False,
        ),
        sa.Column("source", sa.String(length=25), nullable=False),
        sa.Column(
            "source_evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "review_status",
            sa.String(length=20),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "current_axis IN ('long', 'short', 'unknown')",
            name=op.f("ck_lesion_measurements_current_axis"),
        ),
        sa.CheckConstraint(
            "current_size_mm >= 0 AND current_size_mm <> 'NaN'::numeric",
            name=op.f("ck_lesion_measurements_current_size"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(source_evidence) = 'object'",
            name=op.f("ck_lesion_measurements_source_evidence_object"),
        ),
        sa.CheckConstraint(
            "presence IN ('present', 'absent', 'uncertain', 'unknown')",
            name=op.f("ck_lesion_measurements_presence"),
        ),
        sa.CheckConstraint(
            "previous_axis IN ('long', 'short', 'unknown')",
            name=op.f("ck_lesion_measurements_previous_axis"),
        ),
        sa.CheckConstraint(
            "previous_size_mm >= 0 AND previous_size_mm <> 'NaN'::numeric",
            name=op.f("ck_lesion_measurements_previous_size"),
        ),
        sa.CheckConstraint(
            "reported_role IN ('target', 'non_target', 'unknown')",
            name=op.f("ck_lesion_measurements_reported_role"),
        ),
        sa.CheckConstraint(
            "review_status IN ('pending', 'validated', 'rejected')",
            name=op.f("ck_lesion_measurements_review_status"),
        ),
        sa.CheckConstraint(
            "source IN ('synthetic_reference', 'extraction', 'manual')",
            name=op.f("ck_lesion_measurements_source"),
        ),
        sa.ForeignKeyConstraint(
            ["examination_id", "document_id"],
            ["medical_documents.examination_id", "medical_documents.id"],
            name="fk_measurements_document",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "examination_id"],
            ["examinations.patient_id", "examinations.id"],
            name="fk_measurements_exam",
        ),
        sa.ForeignKeyConstraint(
            ["patient_id", "lesion_id"],
            ["lesions.patient_id", "lesions.id"],
            name="fk_measurements_lesion",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_lesion_measurements")),
        sa.UniqueConstraint(
            "lesion_id",
            "examination_id",
            name=op.f("uq_lesion_measurements_lesion_id_examination_id"),
        ),
    )
    op.create_index(
        "ix_measurements_exam_document",
        "lesion_measurements",
        ["examination_id", "document_id"],
        unique=False,
    )
    op.create_table(
        "extracted_entities",
        sa.Column("extraction_run_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=30), nullable=False),
        sa.Column("excerpt", sa.Text(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("start_offset", sa.Integer(), nullable=False),
        sa.Column("end_offset", sa.Integer(), nullable=False),
        sa.Column("id", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "entity_type IN ('LESION', 'ORGAN', 'ANATOMICAL_LOCATION', 'MEASUREMENT', 'UNIT', 'DATE', 'TEMPORAL_REFERENCE')",
            name=op.f("ck_extracted_entities_entity_type"),
        ),
        sa.CheckConstraint(
            "page >= 1", name=op.f("ck_extracted_entities_positive_page")
        ),
        sa.CheckConstraint(
            "start_offset >= 0 AND end_offset > start_offset",
            name=op.f("ck_extracted_entities_valid_span"),
        ),
        sa.ForeignKeyConstraint(
            ["extraction_run_id"],
            ["extraction_runs.id"],
            name=op.f("fk_extracted_entities_extraction_run_id_extraction_runs"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_extracted_entities")),
    )
    op.create_index(
        "ix_extracted_entities_run_offset",
        "extracted_entities",
        ["extraction_run_id", "start_offset"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_extracted_entities_run_offset", table_name="extracted_entities")
    op.drop_table("extracted_entities")
    op.drop_index("ix_measurements_exam_document", table_name="lesion_measurements")
    op.drop_table("lesion_measurements")
    op.drop_index(
        op.f("ix_generated_reports_reviewed_by_id"), table_name="generated_reports"
    )
    op.drop_index(
        "ix_generated_reports_exam_assessment", table_name="generated_reports"
    )
    op.drop_table("generated_reports")
    op.drop_index(op.f("ix_extraction_runs_document_id"), table_name="extraction_runs")
    op.drop_table("extraction_runs")
    op.drop_index("ix_recist_assessments_patient_exam", table_name="recist_assessments")
    op.drop_index("ix_recist_assessments_nadir_exam", table_name="recist_assessments")
    op.drop_index(
        "ix_recist_assessments_baseline_exam", table_name="recist_assessments"
    )
    op.drop_table("recist_assessments")
    op.drop_table("medical_documents")
    op.drop_index(op.f("ix_lesions_selected_by_id"), table_name="lesions")
    op.drop_index("ix_lesions_first_exam", table_name="lesions")
    op.drop_table("lesions")
    op.drop_index(
        "uq_examinations_patient_baseline",
        table_name="examinations",
        postgresql_where=sa.text("is_baseline"),
    )
    op.drop_index("ix_examinations_patient_date", table_name="examinations")
    op.drop_table("examinations")
    op.drop_index("ix_audit_logs_entity_date", table_name="audit_logs")
    op.drop_index(op.f("ix_audit_logs_actor_user_id"), table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_table("users")
    op.drop_table("patients")
    op.drop_table("knowledge_sources")
    op.drop_index("ix_benchmarks_dataset_split_method", table_name="benchmark_results")
    op.drop_table("benchmark_results")
