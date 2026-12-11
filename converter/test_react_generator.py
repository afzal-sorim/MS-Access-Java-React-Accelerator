"""Generator output + LLM tuning tests.

All tests are offline: LLM-backed steps are disabled (ui_reasoning="none") or
served by fake providers, so they verify deterministic behaviour only.
Table/form names below are arbitrary fixtures — assertions are derived from
them dynamically, never from hardcoded generated names.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from converter.app.ir.models import (
    ApplicationIR, TableIR, ColumnIR, IndexIR, FormIR, ControlIR,
)
from converter.app.generators.react.generator import ReactGenerator
from converter.app.llm import tuning
from converter.app.llm.provider import LLMProvider, LLMConfig, LLMResponse, LLMProviderType

THEMES = ["classic", "modern_dashboard", "material", "exact", "operations_workspace"]


def _app_ir() -> ApplicationIR:
    return ApplicationIR(
        application_name="Fixture App",
        tables=[
            TableIR(
                name="tblWidget",
                columns=[
                    ColumnIR(name="WidgetKey", access_type="Long Integer", auto_number=True),
                    ColumnIR(name="Title", access_type="Text"),
                ],
                indexes=[IndexIR(name="PrimaryKey", columns=["WidgetKey"], primary=True)],
            ),
        ],
        forms=[
            FormIR(
                name="frmWidget",
                record_source="tblWidget",
                caption="Widgets",
                controls=[ControlIR(name="txtTitle", control_type="TextBox",
                                    control_source="Title", caption="Title")],
            ),
            # Record source that is neither a table nor a known query
            FormIR(
                name="frmOrphanView",
                record_source="qryOrphanView",
                caption="Orphan",
                controls=[ControlIR(name="txtX", control_type="TextBox",
                                    control_source="X", caption="X")],
            ),
        ],
    )


@pytest.fixture(autouse=True)
def _no_llm_mock_data(monkeypatch):
    monkeypatch.setattr(ReactGenerator, "_generate_mock_data", lambda self: {})


def _generate(theme: str, tmp_path: Path) -> tuple[ReactGenerator, dict[str, str]]:
    gen = ReactGenerator(_app_ir(), ui_style=theme, ui_reasoning="none")
    files = gen.generate(tmp_path)
    rel = {Path(k).relative_to(tmp_path).as_posix(): v for k, v in files.items()}
    return gen, rel


# ---------------------------------------------------------------- generator


@pytest.mark.parametrize("theme", THEMES)
def test_tooling_files_present(theme, tmp_path):
    _, files = _generate(theme, tmp_path)
    for required in ("eslint.config.js", ".prettierrc", "vitest.config.js",
                     "README.md", "package.json", "src/test/setup.js"):
        assert required in files, required
    assert ".eslintrc.cjs" not in files
    pkg = json.loads(files["package.json"])
    assert pkg["scripts"]["lint"] == "eslint src"
    for dep in ("eslint", "@eslint/js", "globals", "eslint-plugin-react",
                "eslint-plugin-react-hooks", "eslint-plugin-jsx-a11y", "prettier",
                "vitest", "@testing-library/react", "jsdom"):
        assert dep in pkg["devDependencies"], dep
    assert "axios" in pkg["dependencies"]


@pytest.mark.parametrize("theme", THEMES)
def test_every_imported_service_exists(theme, tmp_path):
    _, files = _generate(theme, tmp_path)
    import re
    for path, content in files.items():
        if not path.endswith((".jsx", ".js")) or "__tests__" in path:
            continue
        for match in re.finditer(r"from '(\.\.?/(?:\.\./)*services/(\w+Service))'", content):
            service = f"src/services/{match.group(2)}.js"
            assert service in files, f"{path} imports missing {service}"


@pytest.mark.parametrize("theme", THEMES)
def test_app_shell_decomposed(theme, tmp_path):
    _, files = _generate(theme, tmp_path)
    assert "src/routes/AppRouter.jsx" in files
    assert "src/components/layout/AppLayout.jsx" in files
    assert "src/services/apiClient.js" in files
    assert "src/services/api.js" not in files
    assert len(files["src/App.jsx"].splitlines()) < 40


@pytest.mark.parametrize("theme", THEMES)
def test_page_render_tests_generated(theme, tmp_path):
    gen, files = _generate(theme, tmp_path)
    assert gen._page_test_targets, "expected at least one data-bound page"
    for target in gen._page_test_targets:
        test = files[f"src/pages/__tests__/{target['page_name']}Page.test.jsx"]
        assert f"services/{target['api_name']}Service" in test
        if target["has_form"]:
            assert f"{target['page_name']}FormPage" in test


def test_entity_service_uses_access_primary_key(tmp_path):
    gen, files = _generate("classic", tmp_path)
    table = gen.app.tables[0]
    entity = gen._to_pascal(table.name)
    pk = gen._pk_map[table.name]
    service = files[f"src/services/{entity}Service.js"]
    assert f"'{gen._to_camel(pk)}'" in service
    assert "matchesId" in service
    assert "VITE_API_BASE" in files["src/services/apiClient.js"]


def test_exact_form_uses_shared_components(tmp_path):
    _, files = _generate("exact", tmp_path)
    forms = [v for k, v in files.items() if k.endswith("FormPage.jsx")]
    assert forms
    for code in forms:
        assert "components/common/Button" in code
        assert "components/common/ErrorMessage" in code


def test_legacy_path_still_emits_api_js(tmp_path):
    gen = ReactGenerator(_app_ir(), use_theme_engine=False)
    files = {Path(k).relative_to(tmp_path).as_posix(): v for k, v in gen.generate(tmp_path).items()}
    assert "src/services/api.js" in files
    assert "src/App.jsx" in files


# ---------------------------------------------------------------- LLM tuning


class _FakeProvider(LLMProvider):
    """Records effective sampling and replays scripted responses."""

    def __init__(self, responses):
        super().__init__(LLMConfig(provider_type=LLMProviderType.OLLAMA, model="fake",
                                   base_url="http://x", temperature=0.7, max_tokens=999))
        self.responses = list(responses)
        self.calls: list[dict] = []

    def generate(self, prompt, system_prompt=None, json_mode=False):
        self.calls.append({"prompt": prompt,
                           "temperature": self._effective_temperature(),
                           "max_tokens": self._effective_max_tokens()})
        return LLMResponse(content=self.responses.pop(0), model="fake", tokens_used=0)

    def generate_structured(self, prompt, schema, system_prompt=None):
        raise NotImplementedError


def test_clean_and_extract_json_handles_reasoning_and_fences():
    raw = '<think>let me reason {not json}</think>\n```json\n{"a": [1, 2]}\n```'
    assert tuning.extract_json(raw) == {"a": [1, 2]}
    assert tuning.extract_json('Sure! Here it is: [{"x": 1}] thanks') == [{"x": 1}]
    with pytest.raises(ValueError):
        tuning.extract_json("no json here")


def test_task_profile_applied_and_restored():
    provider = _FakeProvider(['{"ok": true}'])
    tuning.task_generate(provider, "build_repair", "p", json_mode=True)
    profile = tuning.resolve_profile("build_repair")
    assert provider.calls[0]["temperature"] == profile.temperature
    assert provider.calls[0]["max_tokens"] == profile.max_tokens
    # Overrides do not leak into later, untuned calls
    assert provider._effective_temperature() == 0.7
    assert provider._effective_max_tokens() == 999


def test_angular_task_profiles_are_deterministic():
    angular_planner = tuning.resolve_profile("angular_ui_planner")
    angular_repair = tuning.resolve_profile("angular_build_repair")
    angular_generation = tuning.resolve_profile("angular_generation")

    assert angular_planner is not None
    assert angular_planner.temperature == 0.0
    assert angular_repair is not None
    assert angular_repair.temperature == 0.0
    assert angular_generation is not None
    assert angular_generation.temperature == 0.1


def test_task_profile_env_override(monkeypatch):
    monkeypatch.setenv("LLM_TEMP_SUMMARIZER", "0.5")
    monkeypatch.setenv("LLM_MAX_TOKENS_SUMMARIZER", "1234")
    profile = tuning.resolve_profile("summarizer")
    assert profile.temperature == 0.5 and profile.max_tokens == 1234
    monkeypatch.setenv("LLM_TEMP_SUMMARIZER", "not-a-number")
    assert tuning.resolve_profile("summarizer").temperature == tuning.TASK_PROFILES["summarizer"].temperature


def test_generate_json_retries_with_validation_error():
    provider = _FakeProvider(['{"topics": []}', '{"topics": [{"title": "T", "page_ids": ["p1"]}]}'])

    def validate(value):
        return None if value.get("topics") else "topics must not be empty"

    result = tuning.generate_json(provider, "nav_grouping", "prompt", validate=validate)
    assert result["topics"][0]["page_ids"] == ["p1"]
    assert len(provider.calls) == 2
    assert "topics must not be empty" in provider.calls[1]["prompt"]


def test_generate_json_returns_none_for_fallback():
    provider = _FakeProvider(["garbage", "still garbage"])
    assert tuning.generate_json(provider, "ui_planner", "prompt") is None


def test_plain_provider_without_task_support_still_works():
    class Plain:
        def generate(self, prompt, system_prompt=None, json_mode=False):
            return LLMResponse(content='{"v": 1}', model="m", tokens_used=0)

    assert tuning.generate_json(Plain(), "summarizer", "p") == {"v": 1}


def test_dashboard_topics_fall_back_when_llm_invalid(monkeypatch):
    from converter.app.generators.react.ui.dashboard_topics import DashboardTopicPlanner
    import converter.app.llm.provider as provider_mod

    fake = _FakeProvider(['{"topics": [{"title": "A", "page_ids": ["page_0"]}]}'] * 2)
    monkeypatch.setattr(provider_mod, "get_default_provider", lambda: fake)
    pages = [{"dashboard_id": "page_0", "nav_link_text": "One"},
             {"dashboard_id": "page_1", "nav_link_text": "Two"}]
    topics = DashboardTopicPlanner().group(pages)
    # Missing page_1 in both attempts → deterministic single-group fallback
    assert topics == [{"title": "Application Workspaces", "page_ids": ["page_0", "page_1"]}]
    assert all(call["temperature"] == 0.0 for call in fake.calls)
