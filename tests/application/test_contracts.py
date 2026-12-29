from context_aware_translation.application.contracts.app_setup import (
    AppSetupState,
    ConnectionDraft,
    ConnectionStatus,
    ConnectionSummary,
    ProviderCard,
    SetupWizardMode,
    SetupWizardState,
    WorkflowProfileDetail,
    WorkflowProfileKind,
    WorkflowStepId,
    WorkflowStepRoute,
)
from context_aware_translation.application.contracts.common import (
    AcceptedCommand,
    BlockerCode,
    BlockerInfo,
    DocumentRef,
    DocumentRowActionKind,
    DocumentSection,
    NavigationTarget,
    NavigationTargetKind,
    ProjectRef,
    ProviderKind,
    QueueActionKind,
    QueueStatus,
    SurfaceStatus,
    UserMessage,
    UserMessageSeverity,
)
from context_aware_translation.application.contracts.document import (
    DocumentExportState,
    DocumentImagesState,
    DocumentImagesToolbarState,
    DocumentTranslationState,
    DocumentWorkspaceState,
    ImageAssetState,
    TranslationUnitActionState,
    TranslationUnitKind,
    TranslationUnitState,
)
from context_aware_translation.application.contracts.project_setup import ProjectSetupState
from context_aware_translation.application.contracts.queue import QueueItem, QueueState
from context_aware_translation.application.contracts.terms import (
    TermsScope,
    TermsScopeKind,
    TermsTableState,
    TermStatus,
    TermTableRow,
)
from context_aware_translation.application.contracts.work import (
    ContextFrontierState,
    DocumentRowAction,
    WorkboardState,
    WorkDocumentRow,
)
from context_aware_translation.application.errors import ApplicationError, ApplicationErrorCode, ApplicationErrorPayload
from context_aware_translation.application.runtime import (
    build_connection_summary,
    build_workflow_profile_detail,
    build_workflow_profile_payload,
    recommended_workflow_profile_from_drafts,
)
from context_aware_translation.llm.response_formats import (
    json_object_response_format,
    translation_json_schema_response_format,
)
from context_aware_translation.storage.models.endpoint_profile import EndpointProfile

_DEEPSEEK_THINKING_KWARGS = {"extra_body": {"thinking": {"type": "enabled"}}}
_DEEPSEEK_TRANSLATION_KWARGS = {
    **_DEEPSEEK_THINKING_KWARGS,
    "response_format": json_object_response_format(),
}


def _openai_translation_kwargs(reasoning_effort: str) -> dict[str, object]:
    return {
        "reasoning_effort": reasoning_effort,
        "response_format": translation_json_schema_response_format(),
    }


def _profile(*, profile_id: str, name: str, kind: WorkflowProfileKind) -> WorkflowProfileDetail:
    return WorkflowProfileDetail(
        profile_id=profile_id,
        name=name,
        kind=kind,
        target_language="English",
        routes=[
            WorkflowStepRoute(
                step_id=WorkflowStepId.TRANSLATOR,
                step_label="Translator",
                connection_id="conn-gemini",
                connection_label="Gemini",
                model="gemini-3-flash-preview",
            ),
            WorkflowStepRoute(
                step_id=WorkflowStepId.OCR,
                step_label="OCR",
                connection_id="conn-gemini",
                connection_label="Gemini",
                model="gemini-3-flash-preview",
            ),
        ],
        is_default=(kind is WorkflowProfileKind.SHARED),
    )


def test_workboard_state_serializes_cleanly() -> None:
    project = ProjectRef(project_id="proj-1", name="One Piece")
    document = DocumentRef(document_id=4, order_index=4, label="04.png")
    blocker = BlockerInfo(
        code=BlockerCode.NEEDS_REVIEW,
        message="Review this page before continuing.",
        target=NavigationTarget(
            kind=NavigationTargetKind.DOCUMENT_OCR,
            project_id="proj-1",
            document_id=4,
        ),
    )
    row = WorkDocumentRow(
        document=document,
        status=SurfaceStatus.BLOCKED,
        state_summary="Needs OCR review",
        blocker=blocker,
        primary_action=DocumentRowAction(
            kind=DocumentRowActionKind.OPEN_OCR,
            label="Open OCR",
            target=NavigationTarget(
                kind=NavigationTargetKind.DOCUMENT_OCR,
                project_id="proj-1",
                document_id=4,
            ),
        ),
    )
    state = WorkboardState(
        project=project,
        context_frontier=ContextFrontierState(summary="Context ready through 03", blocker=blocker),
        rows=[row],
        setup_blocker=None,
    )

    payload = state.model_dump(mode="json")

    assert payload["project"]["project_id"] == "proj-1"
    assert payload["rows"][0]["status"] == "blocked"
    assert payload["rows"][0]["primary_action"]["kind"] == "open_ocr"
    assert payload["rows"][0]["blocker"]["code"] == "needs_review"


def test_setup_and_document_contracts_are_json_serializable() -> None:
    shared_profile = _profile(profile_id="profile:shared", name="Recommended", kind=WorkflowProfileKind.SHARED)
    project_profile = _profile(
        profile_id="project:proj-1", name="One Piece profile", kind=WorkflowProfileKind.PROJECT_SPECIFIC
    )
    app_setup = AppSetupState(
        connections=[
            ConnectionSummary(
                connection_id="conn-gemini",
                display_name="Gemini",
                provider=ProviderKind.GEMINI,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai",
                default_model="gemini-3-flash-preview",
                status=ConnectionStatus.READY,
            )
        ],
        shared_profiles=[shared_profile],
    )
    project_setup = ProjectSetupState(
        project=ProjectRef(project_id="proj-1", name="One Piece"),
        available_connections=app_setup.connections,
        shared_profiles=[shared_profile],
        selected_shared_profile_id=shared_profile.profile_id,
        project_profile=project_profile,
    )
    translation = DocumentTranslationState(
        workspace=DocumentWorkspaceState(
            project=ProjectRef(project_id="proj-1", name="One Piece"),
            document=DocumentRef(document_id=4, order_index=4, label="04.png"),
            active_tab="translation",
        ),
        units=[
            TranslationUnitState(
                unit_id="chunk-1",
                unit_kind=TranslationUnitKind.CHUNK,
                label="Chunk 1",
                status=SurfaceStatus.READY,
                source_text="全員さっさと降りろ!!!",
                translated_text="Everyone, get down now!!!",
                line_count=1,
                actions=TranslationUnitActionState(can_save=True, can_retranslate=True),
            )
        ],
        current_unit_id="chunk-1",
    )
    export_state = DocumentExportState(
        workspace=translation.workspace,
        can_export=True,
        available_formats=[],
        default_output_path="/tmp/out.epub",
    )
    images_state = DocumentImagesState(
        workspace=translation.workspace.model_copy(update={"active_tab": DocumentSection.IMAGES}),
        assets=[
            ImageAssetState(
                asset_id="source-1",
                label="Image 1",
                status=SurfaceStatus.READY,
                source_id=10,
                translated_text="Everyone, get down now!!!",
                can_run=True,
            )
        ],
        toolbar=DocumentImagesToolbarState(can_run_pending=True),
        active_task_id=None,
    )

    assert app_setup.model_dump(mode="json")["connections"][0]["provider"] == "gemini"
    assert project_setup.model_dump(mode="json")["project_profile"]["kind"] == "project_specific"
    assert translation.model_dump(mode="json")["workspace"]["active_tab"] == "translation"
    assert translation.model_dump(mode="json")["units"][0]["actions"]["can_retranslate"] is True
    assert export_state.model_dump(mode="json")["can_export"] is True
    assert images_state.model_dump(mode="json")["assets"][0]["translated_text"] == "Everyone, get down now!!!"


def test_managed_connection_names_are_hidden_from_display() -> None:
    summary = build_connection_summary(
        EndpointProfile(
            profile_id="conn-1",
            name="recommended-Gemini 2.5 Pro",
            created_at=0.0,
            updated_at=0.0,
            api_key="secret",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            model="gemini-2.5-pro",
        )
    )

    assert summary.display_name == "Gemini 2.5 Pro"
    assert summary.is_managed is True


def test_setup_wizard_state_serializes_for_provider_first_flow() -> None:
    wizard = SetupWizardState(
        available_providers=[
            ProviderCard(
                provider=ProviderKind.GEMINI,
                label="Gemini",
                helper_text="Good for image text reading and image editing.",
            )
        ],
        selected_providers=[ProviderKind.GEMINI],
        recommendation=_profile(profile_id="recommended", name="Recommended", kind=WorkflowProfileKind.SHARED),
    )

    payload = wizard.to_payload()

    assert payload["available_providers"][0]["provider"] == "gemini"
    assert payload["recommendation_mode"] == "balanced"
    assert payload["recommendation"]["routes"][0]["step_id"] == "translator"


def test_recommended_workflow_profile_uses_ranked_step_rules() -> None:
    detail = recommended_workflow_profile_from_drafts(
        [
            ConnectionDraft(display_name="Gemini", provider=ProviderKind.GEMINI, api_key="gkey"),
            ConnectionDraft(display_name="DeepSeek", provider=ProviderKind.DEEPSEEK, api_key="dkey"),
            ConnectionDraft(display_name="OpenAI", provider=ProviderKind.OPENAI, api_key="okey"),
        ],
        name="Wizard Profile",
        target_language="English",
        recommendation_mode=SetupWizardMode.QUALITY,
    )

    route_map = {route.step_id: route for route in detail.routes}
    assert route_map[WorkflowStepId.EXTRACTOR].model == "deepseek-v4-flash"
    assert route_map[WorkflowStepId.EXTRACTOR].step_config == {
        "max_gleaning": 1,
        "kwargs": _DEEPSEEK_THINKING_KWARGS,
    }
    assert route_map[WorkflowStepId.SUMMARIZER].model == "deepseek-v4-flash"
    assert route_map[WorkflowStepId.SUMMARIZER].step_config["kwargs"] == _DEEPSEEK_THINKING_KWARGS
    assert route_map[WorkflowStepId.GLOSSARY_TRANSLATOR].model == "deepseek-v4-pro"
    assert route_map[WorkflowStepId.GLOSSARY_TRANSLATOR].step_config["kwargs"] == _DEEPSEEK_THINKING_KWARGS
    assert route_map[WorkflowStepId.TRANSLATOR].model == "deepseek-v4-pro"
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["kwargs"] == _DEEPSEEK_TRANSLATION_KWARGS
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["max_tokens_per_llm_call"] == 3500
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["chunk_size"] == 1000
    assert route_map[WorkflowStepId.POLISH].model == "deepseek-v4-pro"
    assert route_map[WorkflowStepId.POLISH].connection_id == "recommended-DeepSeek V4 Pro"
    assert route_map[WorkflowStepId.POLISH].connection_label == "DeepSeek V4 Pro"
    assert route_map[WorkflowStepId.POLISH].step_config["kwargs"] == _DEEPSEEK_TRANSLATION_KWARGS
    assert route_map[WorkflowStepId.REVIEWER].model == "deepseek-v4-pro"
    assert route_map[WorkflowStepId.REVIEWER].step_config["kwargs"] == _DEEPSEEK_THINKING_KWARGS
    assert route_map[WorkflowStepId.OCR].model == "gemini-3.1-flash"
    assert route_map[WorkflowStepId.OCR].step_config["kwargs"] == {"reasoning_effort": "none"}
    assert route_map[WorkflowStepId.IMAGE_REEMBEDDING].model == "gemini-3-pro-image-preview"
    assert route_map[WorkflowStepId.IMAGE_REEMBEDDING].step_config["backend"] == "gemini"
    assert route_map[WorkflowStepId.IMAGE_REEMBEDDING].step_config == {"backend": "gemini"}
    assert route_map[WorkflowStepId.MANGA_TRANSLATOR].model == "gemini-3.1-pro"
    assert route_map[WorkflowStepId.MANGA_TRANSLATOR].step_config["kwargs"] == {"reasoning_effort": "high"}
    assert WorkflowStepId.TRANSLATOR_BATCH not in route_map


def test_connection_draft_defaults_deepseek_concurrency() -> None:
    draft = ConnectionDraft(display_name="DeepSeek", provider=ProviderKind.DEEPSEEK, api_key="dkey")
    flash_draft = ConnectionDraft(
        display_name="DeepSeek Flash",
        provider=ProviderKind.DEEPSEEK,
        api_key="dkey",
        default_model="deepseek-v4-flash",
    )

    assert draft.concurrency == 500
    assert flash_draft.concurrency == 2500


def test_recommended_workflow_profile_uses_luna_for_all_text_and_vision_steps() -> None:
    detail = recommended_workflow_profile_from_drafts(
        [ConnectionDraft(display_name="OpenAI", provider=ProviderKind.OPENAI, api_key="okey")],
        name="Wizard Profile",
        target_language="English",
        recommendation_mode=SetupWizardMode.QUALITY,
    )

    route_map = {route.step_id: route for route in detail.routes}
    luna_steps = {
        WorkflowStepId.EXTRACTOR,
        WorkflowStepId.SUMMARIZER,
        WorkflowStepId.GLOSSARY_TRANSLATOR,
        WorkflowStepId.TRANSLATOR,
        WorkflowStepId.POLISH,
        WorkflowStepId.REVIEWER,
        WorkflowStepId.OCR,
        WorkflowStepId.MANGA_TRANSLATOR,
    }
    assert {route_map[step_id].model for step_id in luna_steps} == {"gpt-6-luna"}
    assert {route_map[step_id].connection_label for step_id in luna_steps} == {"GPT-6 Luna"}
    assert route_map[WorkflowStepId.EXTRACTOR].step_config == {"max_gleaning": 1}
    assert route_map[WorkflowStepId.OCR].step_config == {"kwargs": {"reasoning_effort": "none"}}
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["kwargs"] == _openai_translation_kwargs("high")
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["max_tokens_per_llm_call"] == 4000
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["chunk_size"] == 1000
    assert route_map[WorkflowStepId.POLISH].step_config["kwargs"] == _openai_translation_kwargs("high")
    assert route_map[WorkflowStepId.IMAGE_REEMBEDDING].model == "gpt-image-2.6-sunburst"
    assert route_map[WorkflowStepId.IMAGE_REEMBEDDING].connection_label == "GPT-Image-2.6 Sunburst"
    assert route_map[WorkflowStepId.IMAGE_REEMBEDDING].step_config == {"backend": "openai"}


def test_recommended_workflow_profile_preserves_gemini_json_mode() -> None:
    detail = recommended_workflow_profile_from_drafts(
        [ConnectionDraft(display_name="Gemini", provider=ProviderKind.GEMINI, api_key="gkey")],
        name="Wizard Profile",
        target_language="English",
        recommendation_mode=SetupWizardMode.QUALITY,
    )

    route_map = {route.step_id: route for route in detail.routes}
    expected_response_format = json_object_response_format()
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["kwargs"]["response_format"] == expected_response_format
    assert route_map[WorkflowStepId.POLISH].step_config["kwargs"]["response_format"] == expected_response_format


def test_recommended_workflow_profile_uses_deepseek_v4_mode_rules() -> None:
    for recommendation_mode, expected_primary_model in (
        (SetupWizardMode.QUALITY, "deepseek-v4-pro"),
        (SetupWizardMode.BALANCED, "deepseek-v4-pro"),
        (SetupWizardMode.BUDGET, "deepseek-v4-flash"),
    ):
        detail = recommended_workflow_profile_from_drafts(
            [ConnectionDraft(display_name="DeepSeek", provider=ProviderKind.DEEPSEEK, api_key="dkey")],
            name="Wizard Profile",
            target_language="English",
            recommendation_mode=recommendation_mode,
        )

        route_map = {route.step_id: route for route in detail.routes}
        assert route_map[WorkflowStepId.EXTRACTOR].model == "deepseek-v4-flash"
        assert route_map[WorkflowStepId.SUMMARIZER].model == "deepseek-v4-flash"
        assert route_map[WorkflowStepId.GLOSSARY_TRANSLATOR].model == expected_primary_model
        assert route_map[WorkflowStepId.TRANSLATOR].model == expected_primary_model
        assert route_map[WorkflowStepId.TRANSLATOR].step_config == {
            "max_tokens_per_llm_call": 3500,
            "chunk_size": 1000,
            "kwargs": _DEEPSEEK_TRANSLATION_KWARGS,
        }
        assert route_map[WorkflowStepId.POLISH].model == expected_primary_model
        assert route_map[WorkflowStepId.POLISH].step_config == {"kwargs": _DEEPSEEK_TRANSLATION_KWARGS}
        assert route_map[WorkflowStepId.REVIEWER].model == "deepseek-v4-pro"
        for route in route_map.values():
            assert route.step_config.get("kwargs", {}).get("reasoning_effort") is None


def test_recommended_workflow_profile_uses_budget_translator_rules() -> None:
    detail = recommended_workflow_profile_from_drafts(
        [ConnectionDraft(display_name="OpenAI", provider=ProviderKind.OPENAI, api_key="okey")],
        name="Wizard Profile",
        target_language="English",
        recommendation_mode=SetupWizardMode.BUDGET,
    )

    route_map = {route.step_id: route for route in detail.routes}
    assert route_map[WorkflowStepId.TRANSLATOR].model == "gpt-6-luna"
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["kwargs"] == _openai_translation_kwargs("low")
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["max_tokens_per_llm_call"] == 4000
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["chunk_size"] == 1000
    assert route_map[WorkflowStepId.POLISH].model == "gpt-6-luna"
    assert route_map[WorkflowStepId.POLISH].step_config["kwargs"] == _openai_translation_kwargs("low")


def test_recommended_workflow_profile_uses_balanced_mode_rules() -> None:
    detail = recommended_workflow_profile_from_drafts(
        [ConnectionDraft(display_name="OpenAI", provider=ProviderKind.OPENAI, api_key="okey")],
        name="Wizard Profile",
        target_language="English",
        recommendation_mode=SetupWizardMode.BALANCED,
    )

    route_map = {route.step_id: route for route in detail.routes}
    assert route_map[WorkflowStepId.TRANSLATOR].model == "gpt-6-luna"
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["kwargs"] == _openai_translation_kwargs("none")
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["max_tokens_per_llm_call"] == 4000
    assert route_map[WorkflowStepId.TRANSLATOR].step_config["chunk_size"] == 1000
    assert route_map[WorkflowStepId.POLISH].model == "gpt-6-luna"
    assert route_map[WorkflowStepId.POLISH].step_config["kwargs"] == _openai_translation_kwargs("medium")


def test_terms_queue_and_errors_expose_ui_safe_contracts() -> None:
    terms = TermsTableState(
        scope=TermsScope(
            kind=TermsScopeKind.DOCUMENT,
            project=ProjectRef(project_id="proj-1", name="One Piece"),
            document=DocumentRef(document_id=4, order_index=4, label="04.png"),
        ),
        rows=[
            TermTableRow(
                term_id=1,
                term_key="ニカ",
                term="ニカ",
                term_type="character",
                translation="Nika",
                description="Sun god reference",
                occurrences=3,
                votes=2,
                reviewed=True,
                status=TermStatus.READY,
            )
        ],
    )
    queue = QueueState(
        items=[
            QueueItem(
                queue_item_id="task-1",
                title="Read text from images",
                project_id="proj-1",
                document_id=4,
                status=QueueStatus.RUNNING,
                related_target=NavigationTarget(
                    kind=NavigationTargetKind.DOCUMENT_OCR,
                    project_id="proj-1",
                    document_id=4,
                ),
                available_actions=[QueueActionKind.CANCEL, QueueActionKind.OPEN_RELATED_ITEM],
            )
        ]
    )
    receipt = AcceptedCommand(
        command_name="run_ocr",
        command_id="cmd-1",
        queue_item_id="task-1",
        message=UserMessage(severity=UserMessageSeverity.INFO, text="OCR queued."),
    )
    error = ApplicationError(
        ApplicationErrorPayload(
            code=ApplicationErrorCode.BLOCKED,
            message="Review this page before continuing.",
            details={"document_id": 4},
        )
    )

    assert terms.model_dump(mode="json")["scope"]["kind"] == "document"
    assert queue.model_dump(mode="json")["items"][0]["available_actions"] == ["cancel", "open_related_item"]
    assert receipt.model_dump(mode="json")["message"]["severity"] == "info"
    assert error.payload.code == ApplicationErrorCode.BLOCKED


def test_workflow_profile_round_trips_step_advanced_config() -> None:
    config = {
        "translation_target_language": "English",
        "ocr_config": {
            "endpoint_profile": "conn-gemini",
            "ocr_dpi": 200,
            "strip_llm_artifacts": False,
            "kwargs": {"reasoning_effort": "none"},
        },
        "translator_config": {
            "endpoint_profile": "conn-gemini",
            "temperature": 0.4,
            "timeout": 180,
            "concurrency": 2,
            "max_tokens_per_llm_call": 6000,
            "chunk_size": 1200,
            "kwargs": {"reasoning_effort": "low"},
        },
        "polish_config": {
            "endpoint_profile": "conn-gemini",
            "timeout": 240,
            "kwargs": {"reasoning_effort": "medium"},
        },
        "image_reembedding_config": {
            "endpoint_profile": "conn-gemini",
            "backend": "openai",
        },
        "translator_batch_config": {
            "batch_size": 50,
        },
        "polish_batch_config": {"batch_size": 75},
    }

    detail = build_workflow_profile_detail(
        profile_id="profile:recommended",
        name="Recommended",
        kind=WorkflowProfileKind.SHARED,
        config=config,
        connection_name_by_id={
            "conn-gemini": "Gemini",
        },
        connection_model_by_id={
            "conn-gemini": "gemini-3-flash-preview",
        },
        connection_base_url_by_id={
            "conn-gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
        },
    )

    ocr_route = next(route for route in detail.routes if route.step_id is WorkflowStepId.OCR)
    assert ocr_route.step_config == {
        "ocr_dpi": 200,
        "strip_llm_artifacts": False,
        "kwargs": {"reasoning_effort": "none"},
    }

    translator_route = next(route for route in detail.routes if route.step_id is WorkflowStepId.TRANSLATOR)
    assert translator_route.step_config == {
        "temperature": 0.4,
        "timeout": 180,
        "concurrency": 2,
        "max_tokens_per_llm_call": 6000,
        "chunk_size": 1200,
        "kwargs": {"reasoning_effort": "low"},
    }

    polish_route = next(route for route in detail.routes if route.step_id is WorkflowStepId.POLISH)
    assert polish_route.step_config == {
        "timeout": 240,
        "kwargs": {"reasoning_effort": "medium"},
    }

    batch_route = next(route for route in detail.routes if route.step_id is WorkflowStepId.TRANSLATOR_BATCH)
    assert batch_route.step_config == {
        "translator_batch_size": 50,
        "polish_batch_size": 75,
    }

    payload = build_workflow_profile_payload(base_config=None, profile=detail)
    assert payload["ocr_config"]["ocr_dpi"] == 200
    assert payload["ocr_config"]["strip_llm_artifacts"] is False
    assert payload["ocr_config"]["kwargs"] == {"reasoning_effort": "none"}
    assert payload["translator_config"]["temperature"] == 0.4
    assert payload["translator_config"]["timeout"] == 180
    assert payload["translator_config"]["concurrency"] == 2
    assert payload["translator_config"]["chunk_size"] == 1200
    assert payload["translator_config"]["kwargs"] == {"reasoning_effort": "low"}
    assert payload["polish_config"]["timeout"] == 240
    assert payload["polish_config"]["kwargs"] == {"reasoning_effort": "medium"}
    assert payload["image_reembedding_config"]["backend"] == "openai"
    assert payload["translator_batch_config"]["batch_size"] == 50
    assert payload["polish_batch_config"]["batch_size"] == 75
    assert payload["translation_target_language"] == "英语"


def test_workflow_profile_detail_displays_internal_language_names() -> None:
    detail = build_workflow_profile_detail(
        profile_id="profile:recommended",
        name="Recommended",
        kind=WorkflowProfileKind.SHARED,
        config={"translation_target_language": "英语"},
        connection_name_by_id={},
        connection_model_by_id={},
    )

    assert detail.target_language == "English"


def test_workflow_profile_payload_clears_optional_step_config_when_route_is_blank() -> None:
    detail = WorkflowProfileDetail(
        profile_id="profile:recommended",
        name="Recommended",
        kind=WorkflowProfileKind.SHARED,
        target_language="English",
        routes=[
            WorkflowStepRoute(
                step_id=WorkflowStepId.EXTRACTOR,
                step_label="Extractor",
                connection_id="conn-deepseek",
                connection_label="DeepSeek",
                model="deepseek-chat",
            ),
            WorkflowStepRoute(
                step_id=WorkflowStepId.SUMMARIZER,
                step_label="Summarizer",
                connection_id="conn-deepseek",
                connection_label="DeepSeek",
                model="deepseek-chat",
            ),
            WorkflowStepRoute(
                step_id=WorkflowStepId.GLOSSARY_TRANSLATOR,
                step_label="Glossary translator",
                connection_id="conn-deepseek",
                connection_label="DeepSeek",
                model="deepseek-chat",
            ),
            WorkflowStepRoute(
                step_id=WorkflowStepId.TRANSLATOR,
                step_label="Translator",
                connection_id="conn-deepseek",
                connection_label="DeepSeek",
                model="deepseek-chat",
            ),
            WorkflowStepRoute(
                step_id=WorkflowStepId.OCR,
                step_label="OCR",
            ),
        ],
    )

    payload = build_workflow_profile_payload(
        base_config={
            "translation_target_language": "English",
            "extractor_config": {"endpoint_profile": "conn-deepseek", "model": "deepseek-chat"},
            "summarizor_config": {"endpoint_profile": "conn-deepseek", "model": "deepseek-chat"},
            "glossary_config": {"endpoint_profile": "conn-deepseek", "model": "deepseek-chat"},
            "translator_config": {"endpoint_profile": "conn-deepseek", "model": "deepseek-chat"},
            "ocr_config": {
                "endpoint_profile": "conn-openai",
                "model": "gpt-4.1-mini",
                "ocr_dpi": 200,
            },
        },
        profile=detail,
    )

    assert "ocr_config" not in payload
    assert payload["translator_config"]["endpoint_profile"] == "conn-deepseek"


def test_workflow_profile_detail_falls_back_to_translator_route_for_missing_polish_config() -> None:
    detail = build_workflow_profile_detail(
        profile_id="profile:recommended",
        name="Recommended",
        kind=WorkflowProfileKind.SHARED,
        config={
            "translation_target_language": "English",
            "translator_config": {
                "endpoint_profile": "conn-openai",
                "timeout": 180,
                "chunk_size": 1200,
                "kwargs": {"reasoning_effort": "low"},
            },
        },
        connection_name_by_id={"conn-openai": "OpenAI"},
        connection_model_by_id={"conn-openai": "gpt-4.1-mini"},
    )

    translator_route = next(route for route in detail.routes if route.step_id is WorkflowStepId.TRANSLATOR)
    polish_route = next(route for route in detail.routes if route.step_id is WorkflowStepId.POLISH)

    assert polish_route.connection_id == translator_route.connection_id
    assert polish_route.connection_label == translator_route.connection_label
    assert polish_route.model == translator_route.model
    assert polish_route.step_config == {"timeout": 180, "kwargs": {"reasoning_effort": "low"}}
