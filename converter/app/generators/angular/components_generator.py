"""Generates robust Angular standalone components for dashboard, forms, tables, reports, login, and shared UI."""
from __future__ import annotations

import json
from typing import Any, Dict, List


def _get_name(obj: Any) -> str:
    if isinstance(obj, dict):
        return str(obj.get("name", "Item"))
    return str(getattr(obj, "name", "Item"))


def _get_record_source(obj: Any) -> str:
    if isinstance(obj, dict):
        return str(obj.get("record_source", "(unbound)"))
    return str(getattr(obj, "record_source", "(unbound)"))


def _get_controls(form_obj: Any) -> List[Any]:
    if isinstance(form_obj, dict):
        return form_obj.get("controls", [])
    return getattr(form_obj, "controls", [])


def _get_binding_name(control: Any) -> str:
    control_source = (
        control.get("control_source")
        if isinstance(control, dict)
        else getattr(control, "control_source", None)
    )
    source = str(control_source or "").strip()
    name = source if source and not source.startswith("=") else _get_name(control)
    return "".join(ch for ch in name if ch.isalnum())


def _get_control_property(control: Any, key: str, default: Any = None) -> Any:
    if isinstance(control, dict):
        return control.get(key, default)
    return getattr(control, key, default)


def _normalized_control_type(control: Any) -> str:
    raw = str(_get_control_property(control, "control_type", "TextBox") or "TextBox")
    compact = "".join(ch for ch in raw.lower() if ch.isalnum())
    aliases = {
        "label": "Label",
        "line": "Line",
        "rectangle": "Rectangle",
        "image": "Image",
        "command": "CommandButton",
        "commandbutton": "CommandButton",
        "button": "CommandButton",
        "subform": "SubForm",
        "tabcontrol": "TabControl",
        "combobox": "ComboBox",
        "listbox": "ListBox",
        "checkbox": "CheckBox",
        "optiongroup": "OptionGroup",
        "calculated": "Calculated",
        "textbox": "TextBox",
    }
    return aliases.get(compact, raw)


def generate_dashboard_component(
    project_name: str,
    tables: List[str],
    forms: List[Any],
    reports: List[Any],
    angular_version: str = "",
) -> str:
    """Generate Dashboard component TypeScript and HTML template."""
    angular_label = f"Angular {angular_version}" if angular_version else "Angular"
    table_card_list = []
    for t in tables[:12]:
        clean_t = "".join(c for c in t if c.isalnum()) or "Table"
        if clean_t[0].isdigit():
            clean_t = "Item" + clean_t
        slug = clean_t.lower()
        table_card_list.append(f"""
      <div class="p-6 bg-white rounded-lg shadow-md border border-gray-100 hover:shadow-lg transition">
        <h3 class="text-lg font-semibold text-gray-800 capitalize">{t}</h3>
        <p class="text-3xl font-bold text-blue-600 mt-2">Active Table</p>
        <div class="mt-4 flex gap-2">
          <button routerLink="/tables/{slug}" class="px-3 py-1.5 bg-blue-600 text-white rounded text-sm hover:bg-blue-700 transition">View Records</button>
        </div>
      </div>""")
    table_cards = "".join(table_card_list)

    form_items = []
    for f in forms[:16]:
        f_name = _get_name(f)
        rec_src = _get_record_source(f)
        clean_f = "".join(c for c in f_name if c.isalnum()) or "Item"
        if clean_f[0].isdigit():
            clean_f = "Item" + clean_f
        slug = clean_f.lower()
        form_items.append(f"""
      <a routerLink="/forms/{slug}" class="p-4 bg-white rounded-lg shadow-sm border border-gray-200 hover:border-blue-500 transition flex items-center justify-between">
        <div>
          <span class="text-xs font-semibold px-2 py-1 bg-indigo-50 text-indigo-700 rounded">Access Form</span>
          <h4 class="text-md font-bold text-gray-800 mt-1">{f_name}</h4>
          <p class="text-xs text-gray-500 mt-0.5">RecordSource: {rec_src or '(unbound)'}</p>
        </div>
        <span class="text-blue-600 font-bold">&rarr;</span>
      </a>""")
    form_items_str = "".join(form_items)

    report_items = []
    for r in reports[:8]:
        r_name = _get_name(r)
        report_items.append(f"""
      <div class="p-4 bg-white rounded-lg shadow-sm border border-gray-200 flex items-center justify-between">
        <div>
          <span class="text-xs font-semibold px-2 py-1 bg-emerald-50 text-emerald-700 rounded">Report</span>
          <h4 class="text-md font-bold text-gray-800 mt-1">{r_name}</h4>
        </div>
      </div>""")
    report_items_str = "".join(report_items)

    return f"""import {{ Component, OnInit }} from '@angular/core';
import {{ CommonModule }} from '@angular/common';
import {{ RouterModule }} from '@angular/router';
import {{ ApiService }} from '../core/services/api.service';

@Component({{
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule],
  template: `
    <div class="p-8 max-w-7xl mx-auto">
      <header class="mb-8 flex justify-between items-center">
        <div>
          <h1 class="text-3xl font-bold text-gray-900">{project_name} Dashboard</h1>
          <p class="text-gray-600 mt-1">Modernized MS Access Application running on {angular_label} Standalone + Spring Boot</p>
        </div>
        <div class="flex gap-3">
          <button routerLink="/login" class="px-4 py-2 bg-gray-100 text-gray-700 rounded-md text-sm font-medium hover:bg-gray-200 transition">Sign In</button>
        </div>
      </header>

      <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <div class="p-6 bg-gradient-to-r from-blue-500 to-indigo-600 text-white rounded-lg shadow">
          <h2 class="text-sm font-medium uppercase tracking-wider">Tables</h2>
          <p class="text-4xl font-extrabold mt-2">{len(tables)}</p>
        </div>
        <div class="p-6 bg-gradient-to-r from-indigo-500 to-purple-600 text-white rounded-lg shadow">
          <h2 class="text-sm font-medium uppercase tracking-wider">Access Forms</h2>
          <p class="text-4xl font-extrabold mt-2">{len(forms)}</p>
        </div>
        <div class="p-6 bg-gradient-to-r from-emerald-500 to-teal-600 text-white rounded-lg shadow">
          <h2 class="text-sm font-medium uppercase tracking-wider">Reports</h2>
          <p class="text-4xl font-extrabold mt-2">{len(reports)}</p>
        </div>
        <div class="p-6 bg-gradient-to-r from-amber-500 to-orange-600 text-white rounded-lg shadow">
          <h2 class="text-sm font-medium uppercase tracking-wider">Framework</h2>
          <p class="text-2xl font-bold mt-2">{angular_label}</p>
        </div>
      </div>

      <div class="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div class="lg:col-span-2">
          <h2 class="text-xl font-bold text-gray-800 mb-4">Converted Access Forms</h2>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            {form_items_str if form_items_str else '<p class="text-gray-500">No forms discovered.</p>'}
          </div>

          <h2 class="text-xl font-bold text-gray-800 mt-8 mb-4">Database Tables & CRUD</h2>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            {table_cards}
          </div>
        </div>

        <div>
          <h2 class="text-xl font-bold text-gray-800 mb-4">Reports & Analytics</h2>
          <div class="space-y-4">
            {report_items_str if report_items_str else '<p class="text-gray-500">No reports discovered.</p>'}
          </div>
        </div>
      </div>
    </div>
  `
}})
export class DashboardComponent implements OnInit {{
  stats: any = {{}};

  constructor(private api: ApiService) {{}}

  ngOnInit(): void {{
    this.api.getDashboardStats().subscribe({{
      next: (res: any) => this.stats = res,
      error: () => {{}}
    }});
  }}
}}
"""


def generate_form_component(form_obj: Any) -> str:
    """Generate dynamic Angular reactive form component mapping Access controls."""
    form_name = _get_name(form_obj)
    clean_name = "".join(c for c in form_name if c.isalnum())
    record_source = _get_record_source(form_obj)
    controls = _get_controls(form_obj)

    control_inputs = []
    form_group_controls = []
    seen_control_names: set[str] = set()
    lookup_bindings: List[str] = []
    lookup_loaders: List[str] = []
    event_handler_methods: List[str] = []

    for c in controls:
        c_name = _get_name(c) if isinstance(c, (dict, object)) else str(c)
        base_control_name = _get_binding_name(c)
        if not base_control_name:
            continue
        c_type = _normalized_control_type(c)
        c_label = _get_control_property(c, "caption", c_name)
        c_label = str(c_label).strip() if c_label is not None else ""
        c_label = c_label or c_name

        if c_type in {"Label", "Line", "Rectangle", "Image", "SubForm", "TabControl"}:
            if c_type == "Label":
                control_inputs.append(f"""
        <p class="mb-4 text-sm font-medium text-gray-700">{c_label}</p>""")
            elif c_type in {"Line", "Rectangle"}:
                control_inputs.append("""
        <hr class="mb-4 border-gray-200" />""")
            elif c_type == "SubForm":
                control_inputs.append(f"""
        <div class="mb-4 rounded border border-gray-200 p-4 text-sm text-gray-600">
          {c_label}: nested subform requires parent-child data binding.
        </div>""")
            elif c_type == "TabControl":
                control_inputs.append(f"""
        <div class="mb-4 text-sm font-medium text-gray-700">{c_label}</div>""")
            continue

        clean_c_name = base_control_name
        suffix = 2
        while clean_c_name in seen_control_names:
            clean_c_name = f"{base_control_name}{suffix}"
            suffix += 1
        seen_control_names.add(clean_c_name)
        row_source = c.get("row_source", "") if isinstance(c, dict) else getattr(c, "row_source", "") or ""
        required = bool(_get_control_property(c, "required", False))
        validation_rule = str(_get_control_property(c, "validation_rule", "") or "").strip()
        if not required:
            required = bool(validation_rule)
        validator = ", Validators.required" if required else ""
        form_group_controls.append(f"      {clean_c_name}: [''{validator}]")
        c_events = c.get("events", {}) if isinstance(c, dict) else getattr(c, "events", {}) or {}
        if not isinstance(c_events, dict):
            c_events = {}
        event_bindings: List[str] = []
        for event_name, handler_name in c_events.items():
            event_key = str(event_name).lower()
            safe_handler = "".join(ch if ch.isalnum() else "_" for ch in str(handler_name or "")).strip("_")
            if not safe_handler:
                safe_handler = "".join(ch if ch.isalnum() else "_" for ch in f"{clean_c_name}_{event_name}")
            method_name = f"on{safe_handler[:1].upper()}{safe_handler[1:]}"
            if event_key in {"onclick", "click"}:
                event_bindings.append(f'(click)="{method_name}()"')
            elif event_key in {"ondblclick", "dblclick"}:
                event_bindings.append(f'(dblclick)="{method_name}()"')
            elif event_key in {"onchange", "change", "beforeupdate", "afterupdate"}:
                event_bindings.append(f'(change)="{method_name}()"')
            elif event_key in {"ongotfocus", "gotfocus", "onfocus", "focus"}:
                event_bindings.append(f'(focus)="{method_name}()"')
            elif event_key in {"onlostfocus", "lostfocus", "onblur", "blur"}:
                event_bindings.append(f'(blur)="{method_name}()"')
            elif event_key in {"onkeydown", "keydown"}:
                event_bindings.append(f'(keydown)="{method_name}($event)"')
            if method_name not in [line.split("(")[0].replace("  ", "").strip() for line in event_handler_methods]:
                event_handler_methods.append(f"""
  {method_name}(event?: any): void {{
    this.successMessage = '';
    this.errorMessage = 'Source event {str(event_name)} for {clean_c_name} requires manual review of the Access procedure: ' + (event?.type || '{str(event_name)}');
  }}""")
        event_attrs = (" " + " ".join(event_bindings)) if event_bindings else ""

        if c_type in {"ComboBox", "ListBox"}:
            row_source_label = f" RowSource: {row_source}" if row_source else " RowSource not provided"
            required_message = (
                f"""
          <div *ngIf="form.get('{clean_c_name}')?.invalid && form.get('{clean_c_name}')?.touched" class="text-red-500 text-xs mt-1">
            {c_label} is required.
          </div>"""
                if required else ""
            )
            lookup_bindings.append(f"  lookup{clean_c_name}: any[] = [];")
            if row_source:
                row_src_json = json.dumps(row_source)
                lookup_loaders.append(f"""
    this.api.getTableData({row_src_json}).subscribe({{
      next: (rows: any[]) => {{
        this.lookup{clean_c_name} = (Array.isArray(rows) ? rows : []).map((row: any) => ({{
          label: row.label ?? row.name ?? row.Caption ?? row.text ?? String(row?.id ?? ''),
          value: row.id ?? row.ID ?? row
        }}));
      }},
      error: (err: any) => {{
        this.lookupErrors['{clean_c_name}'] = err?.message || 'Unable to load lookup values.';
      }}
    }});""")
            control_inputs.append(f"""
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 mb-1">{c_label} <span class="text-xs text-indigo-600">({c_type})</span></label>
          <select formControlName="{clean_c_name}"{event_attrs} class="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm">
            <option value="">-- Select {c_label} --</option>
            <option *ngFor="let option of lookup{clean_c_name}" [ngValue]="option.value">{{{{ option.label }}}}</option>
          </select>
          <p class="text-xs text-gray-500 mt-1">{row_source_label}</p>
          <p *ngIf="lookupErrors['{clean_c_name}']" class="text-xs text-red-600 mt-1">{{{{ lookupErrors['{clean_c_name}'] }}}}</p>
          {required_message}
        </div>""")
        elif c_type == "CheckBox":
            control_inputs.append(f"""
        <div class="mb-4 flex items-center gap-2">
          <input type="checkbox" formControlName="{clean_c_name}"{event_attrs} class="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded" />
          <label class="text-sm font-medium text-gray-700">{c_label}</label>
        </div>""")
        elif "date" in c_type.lower():
            control_inputs.append(f"""
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 mb-1">{c_label}</label>
          <input type="date" formControlName="{clean_c_name}"{event_attrs} class="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm" />
        </div>""")
        elif c_type == "CommandButton":
            control_inputs.append(f"""
        <div class="mb-4">
          <button type="button"{event_attrs if event_attrs else ' (click)="onSubmit()"' } class="px-4 py-2 bg-indigo-600 text-white rounded text-sm font-medium hover:bg-indigo-700 transition">{c_label}</button>
        </div>""")
        elif c_type == "Calculated":
            control_inputs.append(f"""
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 mb-1">{c_label}</label>
          <input type="text" [value]="form.get('{clean_c_name}')?.value ?? ''" readonly{event_attrs} class="w-full px-3 py-2 border border-gray-200 rounded-md bg-gray-50 text-sm" />
        </div>""")
        else:
            control_inputs.append(f"""
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 mb-1">{c_label}</label>
          <input type="text" formControlName="{clean_c_name}"{event_attrs} placeholder="Enter {c_label}" class="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 text-sm" />
          <div *ngIf="form.get('{clean_c_name}')?.invalid && form.get('{clean_c_name}')?.touched" class="text-red-500 text-xs mt-1">
            {c_label} is required.
          </div>
        </div>""")

    if not control_inputs:
        control_inputs.append("""
        <p class="mb-4 text-sm text-amber-700">No controls were present in the extracted source metadata.</p>""")

    form_group_str = ",\n".join(form_group_controls)
    inputs_str = "".join(control_inputs)
    has_record_source = bool(record_source and record_source != "(unbound)")
    save_action = (
        '<button type="submit" [disabled]="form.invalid" class="px-4 py-2 bg-blue-600 text-white rounded-md text-sm font-medium hover:bg-blue-700 disabled:opacity-50 shadow">Save Record</button>'
        if has_record_source else
        '<p class="text-sm text-amber-700">Saving is unavailable because no RecordSource was extracted.</p>'
    )
    rec_src_json = json.dumps(record_source)
    submit_method = f"""  onSubmit(): void {{
    if (this.form.valid) {{
      this.api.createRecord({rec_src_json}, this.form.value).subscribe({{
        next: () => {{
          alert('Record saved successfully!');
          this.form.reset();
        }},
        error: (err: any) => {{
          alert('Error saving record: ' + (err.message || 'Unknown error'));
        }}
      }});
    }}
  }}""" if has_record_source else """  onSubmit(): void {
    this.errorMessage = 'Saving is unavailable because no RecordSource was extracted.';
  }"""
    lookup_bindings_str = "\n".join(lookup_bindings)
    lookup_loaders_str = "\n".join(lookup_loaders)
    load_record_method = (
        f"""  loadRecord(): void {{
    this.api.getTableData({rec_src_json}).subscribe({{
      next: (rows: any[]) => {{
        if (Array.isArray(rows) && rows.length > 0) {{
          this.form.patchValue(rows[0]);
        }}
      }},
      error: (err: any) => {{
        this.errorMessage = err?.message || 'Unable to load the source record.';
      }}
    }});
  }}

"""
        if has_record_source else
        """  loadRecord(): void {}

"""
    )
    load_lookup_method = (
        f"""  loadLookups(): void {{
{lookup_loaders_str}
  }}

"""
        if lookup_loaders else
        """  loadLookups(): void {}

"""
    )
    event_methods_str = "".join(event_handler_methods)
    form_events = form_obj.get("events", {}) if isinstance(form_obj, dict) else getattr(form_obj, "events", {}) or {}
    form_event_methods: List[str] = []
    if isinstance(form_events, dict):
        for event_name in form_events:
            key = str(event_name).lower()
            if key in {"form_load", "onload", "onopen", "form_open", "open"}:
                form_event_methods.append("""
  runFormOpenEvent(): void {
    this.loadRecord();
    this.loadLookups();
  }""")
    form_event_method_str = "\n".join(form_event_methods)
    ng_init_calls = (
        "    this.runFormOpenEvent();"
        if form_event_methods
        else "    this.loadRecord();\n    this.loadLookups();"
    )

    return f"""import {{ Component, OnInit }} from '@angular/core';
import {{ CommonModule }} from '@angular/common';
import {{ FormBuilder, FormGroup, ReactiveFormsModule, Validators }} from '@angular/forms';
import {{ ApiService }} from '../../core/services/api.service';

@Component({{
  selector: 'app-{form_name.lower()}',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  template: `
    <div class="p-8 max-w-4xl mx-auto">
      <div class="bg-white shadow rounded-lg p-6 border border-gray-200">
        <div class="flex justify-between items-center mb-4">
          <div>
            <h1 class="text-2xl font-bold text-gray-900">Form: {form_name}</h1>
            <p class="text-sm text-gray-500">RecordSource: {record_source}</p>
          </div>
          <span class="px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-xs font-semibold">Active Access Form</span>
        </div>

        <form [formGroup]="form" (ngSubmit)="onSubmit()">
          {inputs_str}
          <div class="flex justify-end gap-3 mt-6 pt-4 border-t border-gray-100">
            <button type="button" (click)="resetForm()" class="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50">Reset</button>
            {save_action}
          </div>
        </form>
      </div>
    </div>
  `
}})
export class {clean_name}FormComponent implements OnInit {{
  form!: FormGroup;
  successMessage = '';
  errorMessage = '';
  lookupErrors: {{ [key: string]: string }} = {{}};
{lookup_bindings_str}

  constructor(private fb: FormBuilder, private api: ApiService) {{
    this.form = this.fb.group({{
{form_group_str}
    }});
  }}

  ngOnInit(): void {{
{ng_init_calls}
  }}
{load_record_method}{load_lookup_method}
{submit_method}
{form_event_method_str}
{event_methods_str}

  resetForm(): void {{
    this.form.reset();
  }}
}}
"""


def generate_table_component(table_name: str, columns: List[Any] | None = None) -> str:
    """Generate metadata-aware Angular table component with CRUD operations."""
    clean_name = "".join(c for c in table_name if c.isalnum())
    if clean_name and clean_name[0].isdigit():
        clean_name = "Item" + clean_name
    cols = [c for c in (columns or []) if isinstance(c, dict)]
    visible_cols = cols[:6]
    editable_cols = [
        c for c in cols
        if not c.get("auto_number")
        and c.get("name", "") not in ("CreatedDate", "ModifiedDate")
    ]
    header_cells = "".join(
        f'<th class="px-4 py-3 text-left text-xs font-semibold text-gray-600 uppercase">{c.get("name", "")}</th>'
        for c in visible_cols
    )
    data_cells = "".join(
        f'<td class="px-4 py-3 text-sm text-gray-700">{{{{ item.{c.get("name", "")} ?? "" }}}}</td>'
        for c in visible_cols
    )

    control_blocks = []
    form_controls = []
    for c in editable_cols:
        col_name = str(c.get("name", "Field") or "Field")
        safe_name = "".join(ch for ch in col_name if ch.isalnum() or ch == "_")
        required = bool(c.get("required") and not c.get("allow_null"))
        access_type = str(c.get("access_type", "") or "")
        input_type = "date" if "Date/Time" in access_type else "number" if any(k in access_type for k in ("Integer", "Currency", "Double", "Single", "Number")) else "text"
        validator = "[Validators.required]" if required else "[]"
        form_controls.append(f"      {safe_name}: ['', Validators.required]" if required else f"      {safe_name}: ['']")
        control_blocks.append(f"""
        <div>
          <label class="block text-xs font-semibold text-gray-600 mb-1">{col_name}</label>
          <input type="{input_type}" formControlName="{safe_name}" class="w-full px-3 py-2 border border-gray-300 rounded text-sm" />
        </div>""")

    form_controls_str = ",\n".join(form_controls)
    controls_str = "".join(control_blocks)
    primary_col = next((str(c.get("name", "")) for c in cols if c.get("auto_number")), "id")

    tbl_json = json.dumps(table_name)
    return f"""import {{ Component, OnInit }} from '@angular/core';
import {{ CommonModule }} from '@angular/common';
import {{ FormBuilder, FormGroup, ReactiveFormsModule, Validators }} from '@angular/forms';
import {{ FormsModule }} from '@angular/forms';
import {{ ApiService }} from '../../core/services/api.service';

@Component({{
  selector: 'app-{table_name.lower()}',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, FormsModule],
  template: `
    <div class="p-6 max-w-7xl mx-auto">
      <div class="flex flex-wrap justify-between items-center gap-3 mb-5">
        <div>
          <h1 class="text-2xl font-bold text-gray-900">{table_name}</h1>
          <p class="text-sm text-gray-500">Search and manage migrated records.</p>
        </div>
        <div class="flex gap-2">
          <input type="search" [(ngModel)]="searchTerm" (ngModelChange)="applyFilter()" placeholder="Search" class="px-3 py-2 border border-gray-300 rounded text-sm" />
          <button type="button" (click)="openCreate()" class="px-4 py-2 bg-blue-600 text-white rounded text-sm">Add record</button>
        </div>
      </div>

      <div *ngIf="loading" class="py-8 text-center text-gray-500">Loading records...</div>
      <div *ngIf="errorMessage" class="mb-4 px-4 py-3 rounded bg-red-50 text-red-700 text-sm">{{{{ errorMessage }}}}</div>

      <div class="bg-white rounded border border-gray-200 overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50"><tr>{header_cells}<th class="px-4 py-3 text-right text-xs font-semibold text-gray-600 uppercase">Actions</th></tr></thead>
          <tbody>
            <tr *ngFor="let item of filteredItems" class="border-t border-gray-100 hover:bg-gray-50">
              {data_cells}
              <td class="px-4 py-3 text-right whitespace-nowrap">
                <button type="button" (click)="openEdit(item)" class="text-blue-700 mr-3 text-sm">Edit</button>
                <button type="button" (click)="deleteItem(item)" class="text-red-700 text-sm">Delete</button>
              </td>
            </tr>
            <tr *ngIf="!loading && filteredItems.length === 0"><td [attr.colspan]="{len(visible_cols) + 1}" class="px-6 py-10 text-center text-gray-500">No records found.</td></tr>
          </tbody>
        </table>
      </div>

      <div *ngIf="dialogOpen" class="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
        <div class="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-y-auto p-6">
          <div class="flex justify-between items-center mb-5">
            <h2 class="text-lg font-bold">{{{{ editing ? 'Edit' : 'Create' }}}} {table_name}</h2>
            <button type="button" (click)="closeDialog()" class="text-gray-500">Close</button>
          </div>
          <form [formGroup]="form" (ngSubmit)="save()" class="grid grid-cols-1 md:grid-cols-2 gap-4">
            {controls_str}
            <div class="md:col-span-2 flex justify-end gap-2 pt-4 border-t">
              <button type="button" (click)="closeDialog()" class="px-4 py-2 border rounded text-sm">Cancel</button>
              <button type="submit" [disabled]="form.invalid || saving" class="px-4 py-2 bg-blue-600 text-white rounded text-sm disabled:opacity-50">{{{{ saving ? 'Saving...' : 'Save' }}}}</button>
            </div>
          </form>
        </div>
      </div>
    </div>
  `
}})
export class {clean_name}TableComponent implements OnInit {{
  items: any[] = [];
  filteredItems: any[] = [];
  searchTerm = '';
  loading = false;
  saving = false;
  dialogOpen = false;
  editing = false;
  errorMessage = '';
  form: FormGroup;
  private editingId: any = null;

  constructor(private api: ApiService, private fb: FormBuilder) {{
    this.form = this.fb.group({{
{form_controls_str}
    }});
  }}

  ngOnInit(): void {{ this.loadData(); }}

  loadData(): void {{
    this.loading = true;
    this.errorMessage = '';
    this.api.getTableData({tbl_json}).subscribe({{
      next: (res: any) => {{ this.items = Array.isArray(res) ? res : []; this.applyFilter(); this.loading = false; }},
      error: (err: any) => {{ this.errorMessage = err?.message || 'Unable to load records.'; this.loading = false; }}
    }});
  }}

  applyFilter(): void {{
    const term = this.searchTerm.trim().toLowerCase();
    this.filteredItems = term
      ? this.items.filter(item => Object.values(item || {{}}).some(value => String(value ?? '').toLowerCase().includes(term)))
      : [...this.items];
  }}

  openCreate(): void {{
    this.editing = false;
    this.editingId = null;
    this.form.reset();
    this.dialogOpen = true;
  }}

  openEdit(item: any): void {{
    this.editing = true;
    this.editingId = item['{primary_col}'] ?? item.id ?? item.ID;
    this.form.reset(item);
    this.dialogOpen = true;
  }}

  closeDialog(): void {{ this.dialogOpen = false; }}

  save(): void {{
    if (this.form.invalid) {{ this.form.markAllAsTouched(); return; }}
    this.saving = true;
    const request = this.editing
      ? this.api.updateRecord({tbl_json}, this.editingId, this.form.value)
      : this.api.createRecord({tbl_json}, this.form.value);
    request.subscribe({{
      next: () => {{ this.saving = false; this.closeDialog(); this.loadData(); }},
      error: (err: any) => {{ this.saving = false; this.errorMessage = err?.message || 'Unable to save record.'; }}
    }});
  }}

  deleteItem(item: any): void {{
    const id = item['{primary_col}'] ?? item.id ?? item.ID;
    if (id != null && confirm('Delete this record?')) {{
      this.api.deleteRecord({tbl_json}, id).subscribe({{
        next: () => this.loadData(),
        error: (err: any) => {{ this.errorMessage = err?.message || 'Unable to delete record.'; }}
      }});
    }}
  }}
}}
"""


def generate_login_component() -> str:
    """Generate Angular Login component (`login.component.ts`)."""
    return """import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { AuthService } from '../core/services/auth.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  template: `
    <div class="min-h-screen bg-gray-50 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div class="sm:mx-auto sm:w-full sm:max-w-md">
        <h2 class="text-center text-3xl font-extrabold text-gray-900">Sign in to your account</h2>
        <p class="text-center text-sm text-gray-600 mt-2">Access2Java Modernization Platform</p>
      </div>

      <div class="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div class="bg-white py-8 px-4 shadow sm:rounded-lg sm:px-10 border border-gray-200">
          <form [formGroup]="form" (ngSubmit)="onSubmit()" class="space-y-6">
            <div>
              <label class="block text-sm font-medium text-gray-700">Username</label>
              <input type="text" formControlName="username" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 text-sm" />
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700">Password</label>
              <input type="password" formControlName="password" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 text-sm" />
            </div>

            <div>
              <button type="submit" [disabled]="form.invalid" class="w-full flex justify-center py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50">Sign In</button>
            </div>
          </form>
          <div class="mt-6 text-center">
            <a routerLink="/" class="text-sm text-blue-600 hover:underline">&larr; Back to Dashboard</a>
          </div>
        </div>
      </div>
    </div>
  `
})
export class LoginComponent {
  form: FormGroup;

  constructor(private fb: FormBuilder, private auth: AuthService, private router: Router) {
    this.form = this.fb.group({
      username: ['', Validators.required],
      password: ['', Validators.required]
    });
  }

  onSubmit(): void {
    if (this.form.valid) {
      this.auth.login(this.form.value).subscribe({
        next: () => this.router.navigate(['/']),
        error: (err: any) => alert('Login failed: ' + (err.message || 'Invalid credentials'))
      });
    }
  }
}
"""
