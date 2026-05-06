import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class ProjectBase(BaseModel):
    name: str = Field(..., max_length=255)
    description: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=255)
    description: Optional[str] = None


class ProjectResponse(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    document_count: int = 0
    total_size_bytes: int = 0


class DocumentBase(BaseModel):
    filename: str
    file_type: str
    file_size: int
    page_count: Optional[int] = None
    status: str = "uploaded"
    language: Optional[str] = None
    toc_json: Optional[List[Dict[str, Any]]] = None


class DocumentCreate(DocumentBase):
    project_id: str
    file_path: str


class DocumentResponse(DocumentBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    section_count: int = 0


class DocumentSectionBase(BaseModel):
    section_order: int
    page_number: Optional[int] = None
    section_type: str = "text"
    content_original: Optional[str] = None
    content_translated: Optional[str] = None
    latex: Optional[str] = None
    metadata_json: Optional[Dict[str, Any]] = None


class DocumentSectionResponse(DocumentSectionBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID
    created_at: datetime


class TaskBase(BaseModel):
    task_type: str
    status: str = "pending"
    progress_percent: int = 0
    current_step: Optional[int] = None
    total_steps: Optional[int] = None
    estimated_completion: Optional[datetime] = None
    result_json: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class TaskResponse(TaskBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: Optional[uuid.UUID] = None
    llm_config_id: Optional[uuid.UUID] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class CrawlJobBase(BaseModel):
    url: Optional[str] = None
    status: str = "pending"
    pages_crawled: int = 0
    pages_total: Optional[int] = None
    content_extracted: Optional[str] = None
    document_id: Optional[uuid.UUID] = None
    settings_json: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class CrawlJobResponse(CrawlJobBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class CrawlerResponse(BaseModel):
    task_id: str
    crawl_job_id: str
    status: str


class LLMConfigBase(BaseModel):
    name: str
    provider_type: str
    base_url: str
    api_key: Optional[str] = None
    model_name: str
    rank: str
    is_active: bool = True
    is_default: bool = False


class LLMConfigCreate(LLMConfigBase):
    pass


class LLMConfigUpdate(BaseModel):
    name: Optional[str] = None
    provider_type: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    model_name: Optional[str] = None
    rank: Optional[str] = None
    is_active: Optional[bool] = None
    is_default: Optional[bool] = None


class LLMConfigResponse(LLMConfigBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class HighlightBase(BaseModel):
    document_id: uuid.UUID
    section_id: Optional[uuid.UUID] = None
    selected_text: str
    position_json: Optional[Dict[str, Any]] = None
    action_type: str
    agent_results_json: Optional[Dict[str, Any]] = None


class HighlightResponse(HighlightBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime


class StorageAuditBase(BaseModel):
    entity_type: str
    entity_id: Optional[uuid.UUID] = None
    project_id: Optional[uuid.UUID] = None
    file_path: str
    size_bytes: int


class StorageAuditResponse(StorageAuditBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    audited_at: datetime


class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    page_size: int


class TranslationRequest(BaseModel):
    target_language: str = "vi"
    llm_config_id: Optional[str] = None


class CrawlerRequest(BaseModel):
    project_id: str
    url: Optional[str] = None
    title: Optional[str] = None
    use_js_hooks: bool = False
    hook_script: Optional[str] = None
    auto_translate: bool = False
    target_language: Optional[str] = None


class ExportRequest(BaseModel):
    format: str = "pdf"
    mode: str = "bilingual"
    target_language: Optional[str] = None


class AgentResearchRequest(BaseModel):
    document_id: str
    section_id: Optional[str] = None
    selected_text: str
    context: Optional[str] = None


class AgentAskRequest(AgentResearchRequest):
    question: str


class SearchRequest(BaseModel):
    query: str
    document_id: Optional[str] = None
    limit: int = 10


class SearchResult(BaseModel):
    section_id: uuid.UUID
    document_id: uuid.UUID
    section_order: int
    content: str
    similarity: Optional[float] = None
    rank: Optional[float] = None


class CleanupRequest(BaseModel):
    delete_temp_older_than_days: int = 7
    delete_failed_tasks_older_than_days: int = 30
    delete_orphans: bool = True


class CleanupResponse(BaseModel):
    deleted_files: int
    freed_bytes: int


class StorageSummary(BaseModel):
    total_bytes: int
    total_human: str
    by_type: Dict[str, int]
    by_project: List[Dict[str, Any]]
    orphaned_bytes: int


class TestLLMResponse(BaseModel):
    success: bool
    latency_ms: float
    model_info: Optional[str] = None


class CrawlerResponse(BaseModel):
    task_id: str
    crawl_job_id: str
    status: str


class WorkerNodeBase(BaseModel):
    name: str
    queue_name: str = "celery"
    concurrency: int = 2
    is_active: bool = True


class WorkerNodeResponse(WorkerNodeBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    last_seen_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class WorkerNodeUpdate(BaseModel):
    is_active: Optional[bool] = None
    concurrency: Optional[int] = None


class TranslateSectionRequest(BaseModel):
    target_language: str = "vi"
    llm_config_id: Optional[str] = None


__all__ = [
    "ProjectBase",
    "ProjectCreate",
    "ProjectUpdate",
    "ProjectResponse",
    "DocumentBase",
    "DocumentCreate",
    "DocumentResponse",
    "DocumentSectionBase",
    "DocumentSectionResponse",
    "TaskBase",
    "TaskResponse",
    "CrawlJobBase",
    "CrawlJobResponse",
    "CrawlerResponse",
    "LLMConfigBase",
    "LLMConfigCreate",
    "LLMConfigUpdate",
    "LLMConfigResponse",
    "HighlightBase",
    "HighlightResponse",
    "StorageAuditBase",
    "StorageAuditResponse",
    "PaginatedResponse",
    "TranslationRequest",
    "CrawlerRequest",
    "ExportRequest",
    "AgentResearchRequest",
    "AgentAskRequest",
    "SearchRequest",
    "SearchResult",
    "CleanupRequest",
    "CleanupResponse",
    "StorageSummary",
    "TestLLMResponse",
]
