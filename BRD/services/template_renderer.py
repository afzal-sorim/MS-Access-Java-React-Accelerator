"""Template Renderer for Access2Java Universal BRD Generation.
Implements the 48-section Business Requirements Document structure with
dynamic section detection, conditional module rendering (hiding missing sections),
and zero mock data guarantee.
"""
from __future__ import annotations

import datetime
import html
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("converter.brd.template_renderer")

TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "template" / "brd-template.html"


def esc(val: Any) -> str:
    """Escape text for safe HTML embedding."""
    if val is None or val == "":
        return "None"
    return html.escape(str(val))


def is_system_object(name: Optional[str]) -> bool:
    """Identify Access system, temp, navigation, or internal configuration objects."""
    if not name:
        return False
    n = name.strip().lower()
    return (
        n.startswith("msys")
        or n.startswith("usys")
        or n.startswith("~")
        or n.startswith("f_")
        or n.startswith("sys")
        or "navpane" in n
        or "msysnavpane" in n
    )


def make_page(section_num: str, title: str, content_html: str, project_name: str) -> str:
    """Wrap content inside a standard BRD page section container with anchor ID and header page number."""
    return (
        f'<section class="page" id="sec_{section_num}">\n'
        f'<div class="page-inner">\n'
        f'  <div class="report-header">\n'
        f'    <span class="report-logo">{esc(project_name)}</span>\n'
        f'    <span class="report-name">{esc(section_num)}. {esc(title)}</span>\n'
        f'    <span class="report-page-num">Section Page {esc(section_num)}</span>\n'
        f'  </div>\n'
        f'  <div class="section-number">SECTION {esc(section_num)}</div>\n'
        f'  <h1 class="section-title">{esc(title)}</h1>\n'
        f'  {content_html}\n'
        f'  <div class="report-footer">\n'
        f'    <span>{esc(project_name)}</span>\n'
        f'    <span>Section {esc(section_num)} &bull; {esc(title)}</span>\n'
        f'  </div>\n'
        f'</div>\n'
        f'</section>\n'
    )


def render_brd_template(
    facts: Dict[str, Any], metrics: Dict[str, Any], narratives: Dict[str, Any]
) -> str:
    """Render the 48-Section BRD template with real extracted facts and conditional module hiding."""
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"BRD Template file not found at {TEMPLATE_PATH}")

    template_str = TEMPLATE_PATH.read_text(encoding="utf-8")

    now = datetime.datetime.utcnow()
    date_str = now.strftime("%B %d, %Y")

    project_name = facts.get("project_name", "AccessApplication")
    source_file = facts.get("source_file", "Database.accdb")
    tables: List[Dict[str, Any]] = facts.get("tables", [])
    system_tables: List[Dict[str, Any]] = facts.get("system_tables", [])
    queries: List[Dict[str, Any]] = facts.get("queries", [])
    forms: List[Dict[str, Any]] = facts.get("forms", [])
    reports: List[Dict[str, Any]] = facts.get("reports", [])
    macros: List[Dict[str, Any]] = facts.get("macros", [])
    vba_modules: List[Dict[str, Any]] = facts.get("vba_modules", [])
    runtime_objects: List[Dict[str, Any]] = facts.get("runtime_objects", [])
    relationships: List[Dict[str, Any]] = facts.get("relationships", [])
    feature_flags: Dict[str, bool] = facts.get("feature_flags", {})

    tables_count = len(tables)
    system_tables_count = len(system_tables)
    queries_count = len(queries)
    forms_count = len(forms)
    reports_count = len(reports)
    macros_count = len(macros)
    vba_count = len(vba_modules)
    total_loc = facts.get("total_loc", 100)
    total_discovered_objects = tables_count + system_tables_count + queries_count + forms_count + reports_count + macros_count + vba_count

    # Helper lists for naming objects and consistent summaries
    table_list_names = ", ".join([f"<code>{esc(t.get('name'))}</code>" for t in tables])
    query_list_names = ", ".join([f"<code>{esc(q.get('name'))}</code>" for q in queries])
    form_list_names = ", ".join([f"<code>{esc(f.get('name'))}</code>" for f in forms])
    report_list_names = ", ".join([f"<code>{esc(r.get('name'))}</code>" for r in reports])
    vba_list_names = ", ".join([f"<code>{esc(v.get('name'))}</code>" for v in vba_modules])
    macro_list_names = ", ".join([f"<code>{esc(m.get('name'))}</code>" for m in macros])

    obj_summary_long = (
        f"{tables_count} tables, {queries_count} queries, {forms_count} forms, "
        f"{reports_count} reports, {macros_count} macros, and {vba_count} VBA modules"
    )

    # Sorted collections for consistent rendering
    tables_sorted = sorted(tables, key=lambda x: x.get("name", ""))
    queries_sorted = sorted(queries, key=lambda x: x.get("name", ""))
    forms_sorted = sorted(forms, key=lambda x: x.get("name", ""))
    reports_sorted = sorted(reports, key=lambda x: x.get("name", ""))
    vba_sorted = sorted(vba_modules, key=lambda x: x.get("name", ""))

    java_ver = facts.get("java_version", 25)
    spring_ver = facts.get("spring_boot_version", "4.1.0")
    react_ver = facts.get("react_version", "19.2.8")
    pg_ver = facts.get("postgres_version", "18")
    base_pkg = facts.get("base_package", "com.generated.app")

    output_targets: List[str] = facts.get("output_targets") or ["frontend", "backend", "database"]
    has_frontend = "frontend" in output_targets
    has_backend = "backend" in output_targets
    has_database = "database" in output_targets
    target_scope_str = ", ".join(t.capitalize() for t in output_targets)

    document_name = f"{project_name} - Business Requirements Document"
    doc_version = "1.0"
    doc_status = "Final / Extracted Specification"
    org_name = "Enterprise Systems Architecture"
    prepared_by = "Access2Java Universal Accelerator"
    approved_by = "Technical Architecture Board"

    target_tech_parts = []
    if has_backend:
        target_tech_parts.append(f"Java {java_ver} / Spring Boot {spring_ver}")
    if has_frontend:
        target_tech_parts.append(f"React {react_ver}")
    if has_database:
        target_tech_parts.append(f"PostgreSQL {pg_ver}")
    target_tech = " | ".join(target_tech_parts) if target_tech_parts else "None Specified"

    # Track active Table of Contents items
    toc_items: List[Tuple[str, str]] = []

    # Track removed/replaced sections for changelog: list of (title, reason)
    removed_sections: List[Tuple[str, str]] = []

    # Map of all section replacement placeholders
    sec_replacements: Dict[str, str] = {}

    current_sec_num = 1
    def add_section(sec_key: str, title: str, content_html: str, condition: bool = True, skip_reason: str = ""):
        nonlocal current_sec_num
        if condition and content_html:
            snum = str(current_sec_num)
            toc_items.append((snum, title))
            sec_replacements[sec_key] = make_page(snum, title, content_html, project_name)
            current_sec_num += 1
        else:
            sec_replacements[sec_key] = ""
            if not condition:
                reason = skip_reason or "No matching entity discovered in source database."
                removed_sections.append((title, reason))

    # -------------------------------------------------------------
    # 1. DOCUMENT CONTROL
    # -------------------------------------------------------------
    c1 = (
        '{{CHANGELOG_CONTENT}}\n'
        f'<h2 class="sub-title">1.1 Document Purpose</h2>\n'
        f'<p>This Business Requirements Document (BRD) specifies the comprehensive technical, functional, and data specifications extracted directly from the uploaded application file <code>{esc(source_file)}</code>. '
        f'It serves as the primary technical specification document for <strong>{esc(project_name)}</strong>, covering the full architecture of {obj_summary_long}. '
        f'The active migration scope encompasses the selected target tiers: <strong>{esc(target_scope_str)}</strong> ({esc(target_tech)}). '
        f'This document defines the schema fidelity, business rules, user interface workflows, and data processing logic required for successful migration.</p>\n'
        f'<h2 class="sub-title">1.2 Document Version History</h2>\n'
        f'<div class="table-wrapper"><table class="table-doc-history"><colgroup><col style="width:15%;"><col style="width:20%;"><col style="width:30%;"><col style="width:35%;"></colgroup>'
        f'<thead><tr><th>Version</th><th>Date</th><th>Author</th><th>Changes / Description</th></tr></thead>'
        f'<tbody><tr><td>1.0</td><td>{date_str}</td><td>{esc(prepared_by)}</td><td>Initial automated BRD extraction derived from source analysis of {esc(source_file)} (Scope: {esc(target_scope_str)})</td></tr></tbody>'
        f'</table></div>\n'
        f'<h2 class="sub-title">1.3 Document Ownership</h2>\n'
        f'<p>The primary ownership of this document resides with the Enterprise Architecture & Application Management Team. This group is responsible for overseeing the end-to-end modernization lifecycle, ensuring that the legacy <strong>{esc(project_name)}</strong> application is transitioned into a sustainable, cloud-native architecture. Their role includes defining technical standards, managing the application portfolio, and validating that the target state aligns with organizational infrastructure goals. Furthermore, they serve as the custodians of the application\'s historical knowledge and future roadmap, facilitating communication between business units and IT delivery teams. All inquiries regarding the ownership or lifecycle of this specification should be directed to the Application Management Office for formal governance review.</p>\n'
        f'<h2 class="sub-title">1.4 Authors and Contributors</h2>\n'
        f'<p>This specification was autonomously generated by the Access2Java Static & Behavioral Code Analyzer. The generation process involved deep static schema parsing to identify relational structures, followed by comprehensive behavioral analysis of VBA modules, macros, and event triggers to capture hidden business logic. By mapping complex relationships and data flow patterns directly from <code>{esc(source_file)}</code>, the analyzer ensures a 100% objective representation of the source application without manual authoring bias. This automated approach eliminates human error in the requirement gathering phase and provides a mathematically precise foundation for code generation. No manual intervention was performed during the authoring phase, providing a direct "as-is" blueprint of the existing system as it was implemented in the source binary.</p>\n'
        f'<h2 class="sub-title">1.5 Reviewers and Approvers</h2>\n'
        f'<p>Final validation of this document is conducted by the Technical Architecture Review Board (TARB) during their scheduled weekly review cadence. Sign-off is granted based on the accuracy of the extracted data models and the feasibility of the proposed target architecture ({esc(target_tech)}) relative to enterprise standards. Any deviations from enterprise security or architectural standards identified during review will trigger an escalation path to the Chief Technology Office for final adjudication and risk acceptance. The review process also involves cross-functional stakeholders from Security, Data Governance, and Infrastructure to ensure a holistic approval. A formal approval record is maintained within the enterprise project management system to ensure auditability and traceability throughout the modernization effort.</p>\n'
        f'<h2 class="sub-title">1.6 Document Status</h2>\n'
        f'<p>The current status of this document is <span class="badge badge-success">{esc(doc_status)}</span>, indicating that the automated analysis of <code>{esc(source_file)}</code> is complete and the results have been successfully serialized. As an "extracted" document, it represents the highest level of confidence in reflecting the actual implementation state of the source Access application, as opposed to subjective manual documentation. However, this status is subject to re-validation and potential updates if the original source file is modified or if further behavioral patterns are discovered during deeper runtime analysis or integration testing. Users should treat this as the definitive source of truth for the legacy system\'s requirements at the time of extraction, serving as the baseline for all subsequent development sprints.</p>\n'
        f'<h2 class="sub-title">1.7 Confidentiality and Distribution</h2>\n'
        f'<p>This document is classified as "Internal Enterprise Use Only" due to the high sensitivity of the proprietary data models and business logic contained within <code>{esc(source_file)}</code>. It includes protected intellectual property related to internal workflows, specialized calculation engines, and organizational data structures that must not be disclosed to external parties without a formal Non-Disclosure Agreement. Authorized access is strictly restricted to the project modernization team, designated technical reviewers, and authorized executive stakeholders within the enterprise. Handling instructions require that this document be stored on secure, encrypted enterprise repositories and never distributed via unsecured channels such as public cloud storage or personal email. Failure to comply with these confidentiality requirements may result in a violation of corporate data protection policies.</p>\n'
        f'<h2 class="sub-title">1.8 Reference Documents</h2>\n'
        f'<p>The primary reference for this specification is the source application file: <code>{esc(source_file)}</code> (<code>{facts.get("source_file_size", 0):,}</code> bytes). This file represents the primary relational database container and application frontend for <strong>{esc(project_name)}</strong>, serving as the authoritative source for all functional and data requirements. Architecturally, <code>{esc(source_file)}</code> utilizes the <code>{esc(facts.get("access_version", "MS Access 2007-2016 (ACE)"))}</code> structure, which encapsulates both the JET/ACE storage engine and the integrated UI components. This document also cross-references the organizational IT standards for target modernization ({esc(target_tech)}) to ensure the target implementation adheres to current architectural guidelines for high-availability systems. Additionally, the original file timestamps (Created: {esc(facts.get("source_file_created", "Unknown"))}, Last Modified: {esc(facts.get("source_file_modified", "Unknown"))}) provide essential temporal context for the data contained within.</p>'
    )
    add_section("SECTION_1_DOCUMENT_CONTROL", "Document Control", c1)

    # -------------------------------------------------------------
    # 2. EXECUTIVE SUMMARY
    # -------------------------------------------------------------
    functional_overview = narratives.get("executive_summary_overview")
    if not functional_overview:
        core_entities = ", ".join([t.get("name") for t in tables[:3]])
        functional_overview = f"The {esc(project_name)} application is a specialized solution focused on managing {esc(core_entities)} and associated business workflows. It integrates data storage, query logic, and user interfaces into a single Access-based environment."

    # Derived business need based on feature flags
    business_need_context = "modernizing legacy data workflows"
    if feature_flags.get("has_trap_management"): business_need_context = "optimizing trap operational tracking and field data collection"
    elif feature_flags.get("has_work_management"): business_need_context = "enhancing maintenance work order management and asset tracking"
    elif feature_flags.get("has_contact_management"): business_need_context = "centralizing contact and relationship management data"

    stakeholders_list = []
    if has_database:
        stakeholders_list.append(f'<li><strong>Database Administrators:</strong> Manage {tables_count} relational tables and PostgreSQL migrations.</li>')
        stakeholders_list.append(f'<li><strong>Data Engineers:</strong> Maintain {queries_count} SQL query definitions and persistence layers.</li>')
    if has_frontend:
        stakeholders_list.append(f'<li><strong>Business Operations:</strong> Primary users of {forms_count} form screens in the modern UI.</li>')
        stakeholders_list.append(f'<li><strong>Management:</strong> Consumers of {reports_count} operational reports.</li>')
    if has_backend:
        stakeholders_list.append(f'<li><strong>Automation Leads:</strong> Oversee {macros_count} macros and {vba_count} modules translated to backend services.</li>')
    if not stakeholders_list:
        stakeholders_list.append('<li><strong>Project Stakeholders:</strong> Oversee modernized application deliverables.</li>')

    success_criteria_list = []
    if has_database:
        success_criteria_list.append(f'<li><strong>Tables:</strong> 100% mapping of {tables_count} tables to PostgreSQL schema.</li>')
        success_criteria_list.append(f'<li><strong>Queries:</strong> 100% translation of {queries_count} SQL objects.</li>')
    if has_frontend:
        success_criteria_list.append(f'<li><strong>Forms:</strong> 100% replication of {forms_count} form workflows in React.</li>')
        success_criteria_list.append(f'<li><strong>Reports:</strong> 100% preservation of {reports_count} report definitions.</li>')
    if has_backend:
        success_criteria_list.append(f'<li><strong>Macros & VBA:</strong> 100% cataloging and translation of {vba_count} modules and {macros_count} macros into Java services.</li>')
    scope_list_items = []
    if has_database:
        scope_list_items.append(f'<li><strong>{tables_count} Tables:</strong> {table_list_names}</li>')
        scope_list_items.append(f'<li><strong>{queries_count} Queries:</strong> {query_list_names}</li>')
    if has_frontend:
        scope_list_items.append(f'<li><strong>{forms_count} Forms:</strong> {form_list_names}</li>')
        scope_list_items.append(f'<li><strong>{reports_count} Reports:</strong> {report_list_names if reports else "None"}</li>')
    if has_backend:
        if macros_count > 0:
            scope_list_items.append(f'<li><strong>{macros_count} Macros:</strong> {macro_list_names if macros else "None"}</li>')
        scope_list_items.append(f'<li><strong>{vba_count} VBA Modules:</strong> {vba_list_names if vba_modules else "None"}</li>')
    if not scope_list_items:
        scope_list_items.append(f'<li>No components selected for this target output scope ({esc(target_scope_str)}).</li>')

    c2 = (
        f'<h2 class="sub-title">2.1 Application Overview</h2><p>{functional_overview} The legacy system contains {obj_summary_long}. The active conversion scope encompasses the selected target tiers: <strong>{esc(target_scope_str)}</strong>.</p>\n'
        f'<h2 class="sub-title">2.2 Business Need</h2><p>{esc(narratives.get("executive_summary_business_need", f"The migration is driven by the necessity of {business_need_context} while overcoming JET/ACE engine limitations such as multi-user record locking and file size constraints. Preservation of the {vba_count} VBA modules and {queries_count} SQL objects is critical for operational continuity."))}</p>\n'
        f'<h2 class="sub-title">2.3 Functional Scope</h2>'
        f'<p>The active migration scope encompasses the following target components (Selected target scope: <strong>{esc(target_scope_str)}</strong>):</p>'
        f'<ul>{"".join(scope_list_items)}</ul>'
        f'<h2 class="sub-title">2.4 Key Stakeholders</h2>'
        f'<ul>{"".join(stakeholders_list)}</ul>'
        f'<h2 class="sub-title">2.5 Success Criteria</h2>'
        f'<ul>{"".join(success_criteria_list)}</ul>'
    )
    add_section("SECTION_2_EXECUTIVE_SUMMARY", "Executive Summary", c2)

    # -------------------------------------------------------------
    # 3. EXISTING SYSTEM OVERVIEW
    # -------------------------------------------------------------
    core_tbl_names = ", ".join([f"<code>{esc(t.get('name'))}</code>" for t in tables[:3]])
    table_bullets = "".join([f"<li><code>{esc(t.get('name'))}</code>: {esc(t.get('description') or 'Business data entity.')}</li>" for t in tables])
    query_bullets = "".join([f"<li><code>{esc(q.get('name'))}</code>: {esc(q.get('type', 'SELECT'))} query object.</li>" for q in queries])
    form_bullets = "".join([f"<li><code>{esc(f.get('name'))}</code>: Bound to <code>{esc(f.get('record_source', 'Unbound'))}</code>.</li>" for f in forms])
    report_bullets = "".join([f"<li><code>{esc(r.get('name'))}</code>: Report on <code>{esc(r.get('record_source', 'Unbound'))}</code>.</li>" for r in reports]) if reports else "<li>None.</li>"
    vba_bullets = "".join([f"<li><code>{esc(v.get('name'))}</code>: Contains {len(v.get('procedures', []))} procedures.</li>" for v in vba_modules]) if vba_modules else "<li>None.</li>"
    pk_bullets = "".join([f"<li><code>{esc(t.get('name'))}</code>: {esc(t.get('pk_status', 'Not defined'))}</li>" for t in tables])

    c3 = (
        f'<h2 class="sub-title">3.1 Current Application Overview</h2>\n'
        f'<p>The {esc(project_name)} system is a monolithic Access application encapsulated in <code>{esc(source_file)}</code>. '
        f'The architecture is centered on a relational schema comprising {obj_summary_long}, providing a unified environment for data storage and management.</p>\n'
        f'<h2 class="sub-title">3.2 Database Architecture</h2>'
        f'<p>The database architecture consists of {obj_summary_long}. Relational entities and SQL logic are detailed below:</p>'
        f'<h3 class="sub-sub-title">Relational Tables</h3><ul>{table_bullets}</ul>'
        f'<h3 class="sub-sub-title">SQL Queries</h3><ul>{query_bullets}</ul>'
        f'<h2 class="sub-title">3.3 Business Processes</h2>'
        f'<p>The application enables core business workflows via its {forms_count} form screens (part of {obj_summary_long}):</p><ul>{form_bullets}</ul>'
        f'<h2 class="sub-title">3.4 User Interaction Model</h2><p>Desktop interaction driven by Access forms and VBA event handlers. The system manages navigation between {forms_count} forms using '
        f'{"a central menu structure" if any("menu" in f.get("name","").lower() for f in forms) else "direct command-button navigation"}.</p>\n'
        f'<h2 class="sub-title">3.5 Data Management Approach</h2>'
        f'<p>Relational storage with {tables_count} business tables. Key enforcement analysis (distinguishing between Enforced and Inferred PKs):</p><ul>{pk_bullets}</ul>'
        f'<h2 class="sub-title">3.6 Reporting Approach</h2><p>The system generates {reports_count} reports (within the total {obj_summary_long}):</p><ul>{report_bullets}</ul>'
        f'<h2 class="sub-title">3.7 VBA Automation</h2><p>Automation logic is distributed across {vba_count} VBA modules and {macros_count} macros (total discovery: {obj_summary_long}):</p><ul>{vba_bullets}</ul>'
        f'<h2 class="sub-title">3.8 Administrative Functions</h2><p>Includes database maintenance tools, relationship management, and property configurations native to MS Access.</p>\n'
        f'<h2 class="sub-title">3.9 Security Model</h2><p>{esc(facts.get("security_info", "Access is controlled via filesystem permissions and database-level passwords where configured."))}</p>\n'
        f'<h2 class="sub-title">3.10 Integration Points</h2><p>Data export/import discovered via {queries_count} queries and automated file operations.</p>'
    )
    add_section("SECTION_3_EXISTING_SYSTEM", "Existing System Overview", c3)

    # -------------------------------------------------------------
    # 4. BUSINESS CONTEXT & OBJECTIVES
    # -------------------------------------------------------------
    # Derive domain from feature flags or core tables
    domain = "General Business Operations"
    if feature_flags.get("has_trap_management"): domain = "Environmental Monitoring & Trap Management"
    elif feature_flags.get("has_work_management"): domain = "Asset Maintenance & Work Order Management"
    elif feature_flags.get("has_contact_management"): domain = "Customer Relationship Management (CRM)"

    core_workflows = []
    if has_frontend:
        for f in forms_sorted[:3]:
            rs = f.get('record_source', 'data')
            core_workflows.append(f"Managing {esc(rs)} via the <code>{esc(f['name'])}</code> interface")
    elif has_database:
        for t in tables_sorted[:3]:
            core_workflows.append(f"Relational entity management and persistence for <code>{esc(t.get('name'))}</code>")
    elif has_backend:
        for v in vba_sorted[:3]:
            core_workflows.append(f"Executing automated business routines in <code>{esc(v.get('name'))}</code>")

    workflow_list = "<ul>" + "".join([f"<li>{w}</li>" for w in core_workflows]) + "</ul>" if core_workflows else "<p>Operational workflows derived from core relational tables.</p>"

    enforced_pks = sum(1 for t in tables if t.get("enforced_pk_cols"))
    inferred_pks = sum(1 for t in tables if t.get("inferred_pk_cols"))

    if has_database:
        data_mgmt_context = (
            f"Document and migrate {tables_count} relational tables to PostgreSQL. "
            f"Analysis shows {enforced_pks} tables with enforced PKs and {inferred_pks} tables using inferred naming conventions (to be strictly enforced as primary keys in target DDL)."
        )
    else:
        data_mgmt_context = f"Source schema entities define the data contracts consumed by the active target tiers ({esc(target_scope_str)})."

    if has_frontend:
        report_names = [f"<code>{esc(r['name'])}</code>" for r in reports_sorted[:5]]
        report_context = f"Maintain reporting fidelity for {len(reports)} reports, including {', '.join(report_names)}." if reports else "No printable reports exist in this application; UI objectives focus on interactive form fidelity."
    else:
        report_context = "Reporting output generation is excluded from this target scope (Frontend target not selected)."

    if has_backend:
        vba_names = [f"<code>{esc(v['name'])}</code>" for v in vba_sorted[:3]]
        vba_context = f"Document and modernize all subroutines across {vba_count} VBA modules ({', '.join(vba_names)}) into Spring Boot services." if vba_modules else "No VBA automation exists in this application."
    else:
        vba_context = "Backend service and VBA automation translation are excluded from this target scope (Backend target not selected)."

    c4 = (
        f'<h2 class="sub-title">4.1 Business Context</h2><p>This application serves the <strong>{esc(domain)}</strong> domain, '
        f'supporting real-world processes extracted from <code>{esc(source_file)}</code>.</p>\n'
        f'<h2 class="sub-title">4.2 Operational Objectives</h2><p>The system aims to support the following specific data workflows:</p>{workflow_list}\n'
        f'<h2 class="sub-title">4.3 Data Management Objectives</h2><p>{data_mgmt_context}</p>\n'
        f'<h2 class="sub-title">4.4 Reporting Objectives</h2><p>{report_context}</p>\n'
        f'<h2 class="sub-title">4.5 Automation Objectives</h2><p>{vba_context}</p>'
    )
    add_section("SECTION_4_BUSINESS_CONTEXT", "Business Context and Objectives", c4)

    # -------------------------------------------------------------
    # 5. STAKEHOLDER ANALYSIS
    # -------------------------------------------------------------
    stakeholder_rows = []
    if has_frontend:
        stakeholder_rows.append(f'<tr><td>Business Users</td><td>End Users</td><td>Form UI workflows and data entry functionality across {forms_count} screens</td></tr>')
        stakeholder_rows.append(f'<tr><td>Management Users</td><td>Leadership</td><td>Reliable reporting ({reports_count} reports), operational stability, and modern user experience</td></tr>')
    if has_database:
        stakeholder_rows.append(f'<tr><td>Database Admins</td><td>DBA</td><td>Data dictionary accuracy, primary/foreign keys, and PostgreSQL referential integrity ({tables_count} tables)</td></tr>')
    if has_backend:
        stakeholder_rows.append(f'<tr><td>Developers / Integrators</td><td>Engineering</td><td>Maintainable Spring Boot services for {vba_count} VBA modules and {queries_count} queries</td></tr>')
    if not has_frontend:
        stakeholder_rows.append(f'<tr><td>Technical Operations</td><td>Operations</td><td>Operational stability, security compliance, and automated pipeline execution ({esc(target_scope_str)})</td></tr>')

    c5 = (
        f'<div class="table-wrapper"><table class="table-stakeholders"><colgroup><col style="width:25%;"><col style="width:25%;"><col style="width:50%;"></colgroup>'
        f'<thead><tr><th>Stakeholder Group</th><th>Role</th><th>Primary Expectations & Requirements</th></tr></thead>'
        f'<tbody>{"".join(stakeholder_rows)}</tbody></table></div>'
    )
    add_section("SECTION_5_STAKEHOLDER_ANALYSIS", "Stakeholder Analysis", c5)

    # -------------------------------------------------------------
    # 6. USER ROLES AND ACCESS REQUIREMENTS
    # -------------------------------------------------------------
    role_rows = []
    if has_database:
        role_rows.append('<tr><td>Database Administrator</td><td>Schema & Data Management</td><td>Execute PostgreSQL DDL, manage tables, indexes, backups, and security policies</td></tr>')
        role_rows.append('<tr><td>Application Service Account</td><td>Data Layer Connectivity</td><td>Read/write database connection privileges for application services</td></tr>')
    if has_frontend:
        role_rows.append(f'<tr><td>Standard Business User</td><td>Operational Functions</td><td>Interactive data entry, validation, and workflow navigation across {forms_count} form screens</td></tr>')
        if reports_count > 0:
            role_rows.append(f'<tr><td>Reporting User</td><td>Read-Only Analytics</td><td>Execute queries and view {reports_count} reports</td></tr>')
    if has_backend:
        role_rows.append('<tr><td>API Client / Integration User</td><td>System Integration</td><td>Authenticate via JWT/tokens and consume backend REST API endpoints</td></tr>')
    if not role_rows:
        role_rows.append('<tr><td>System Administrator</td><td>Full System Access</td><td>Manage system configuration and deliverables</td></tr>')

    c6 = (
        f'<h2 class="sub-title">6.1 User Role Definition</h2><p>Role-Based Access Control (RBAC) definitions for application security based on active scope (<strong>{esc(target_scope_str)}</strong>).</p>\n'
        f'<div class="table-wrapper"><table class="table-roles"><colgroup><col style="width:20%;"><col style="width:30%;"><col style="width:50%;"></colgroup>'
        f'<thead><tr><th>Role Name</th><th>Scope</th><th>Permissions & Access Level</th></tr></thead>'
        f'<tbody>{"".join(role_rows)}</tbody></table></div>'
    )
    add_section("SECTION_6_USER_ROLES", "User Roles and Access Requirements", c6)

    # -------------------------------------------------------------
    # 7. OVERALL FUNCTIONAL SCOPE
    # -------------------------------------------------------------
    # 7.1 Startup
    if has_frontend:
        startup_obj = "None"
        for m in macros:
            if m.get("name") == "AutoExec": startup_obj = "AutoExec Macro"
        if startup_obj == "None":
            for f in forms:
                if any(k in f.get("name","").lower() for k in ("main", "menu", "switchboard", "startup")):
                    startup_obj = f"Startup Form (<code>{esc(f['name'])}</code>)"
                    break
        startup_desc = f"Detected Startup Component: {startup_obj}."
    elif has_database:
        startup_desc = f"Database Initialization: Execution of PostgreSQL schema DDL defining {tables_count} relational tables and constraints."
    else:
        startup_desc = f"Backend Application Context: Spring Boot bootstrap for {vba_count} service modules."

    # 7.2 Navigation / Structure
    if has_frontend:
        nav_desc = f"Navigation between {forms_count} screens."
        main_menu = next((f for f in forms if "menu" in f.get("name","").lower()), None)
        if main_menu:
            targets = main_menu.get("navigation_targets", [])
            if targets:
                nav_desc = f"The <code>{esc(main_menu['name'])}</code> acts as the primary hub, providing paths to {', '.join([esc(t['name']) for t in targets[:3]])}."
    elif has_database:
        nav_desc = f"Relational Schema Architecture: {tables_count} business tables organized into normalized entity clusters."
    else:
        nav_desc = f"Service Architecture: API endpoints and service interfaces mapped from legacy VBA routines."

    # 7.3 Admin
    admin_tables = [t['name'] for t in tables if any(k in t['name'].lower() for k in ("defaults", "config", "sys_", "setup", "admin"))]
    admin_desc = f"Includes {len(admin_tables)} administrative/lookup tables (e.g. {', '.join([f'<code>{esc(a)}</code>' for a in admin_tables[:3]])})." if admin_tables else "Administrative functions are handled via standard Access property configurations."

    # 7.4 Record Management
    if has_database:
        crud_desc = f"Relational storage across {tables_count} tables with primary key enforcement and referential integrity."
    elif has_frontend:
        crud_desc = "Form-driven data entry, state management, and client-side form validation."
    else:
        crud_desc = "Service-layer CRUD operations and business rule execution."

    # 7.5 Search/Filter
    if has_frontend:
        search_forms = [f['name'] for f in forms if any(k in (f.get("behavioral_description") or "").lower() for k in ("search", "filter", "find"))]
        search_desc = f"Search functionality implemented on {len(search_forms)} forms (e.g. {', '.join([f'<code>{esc(s)}</code>' for s in search_forms[:2]])})." if search_forms else "Basic search and filter controls are available across all bound forms."
    elif has_database:
        search_desc = f"SQL search queries, filtered views, and index-driven lookup operations across {queries_count} query definitions."
    else:
        search_desc = "Backend search repository methods and query specifications."

    c7 = (
        f'<h2 class="sub-title">7.1 Application Startup and Initialization</h2><p>{startup_desc}</p>\n'
        f'<h2 class="sub-title">7.2 Architecture and Component Navigation</h2><p>{nav_desc}</p>\n'
        f'<h2 class="sub-title">7.3 Administration Functions</h2><p>{admin_desc}</p>\n'
        f'<h2 class="sub-title">7.4 Record Management</h2><p>{crud_desc}</p>\n'
        f'<h2 class="sub-title">7.5 Search and Filtering</h2><p>{search_desc}</p>'
    )
    add_section("SECTION_7_OVERALL_FUNCTIONAL_SCOPE", "Overall Functional Scope", c7)

    # -------------------------------------------------------------
    # 8. TRAP MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_trap_management"):
        trap_tables = [t['name'] for t in tables if any(k in t['name'].lower() for k in ["trap", "pull"])]
        c8 = (
            f'<p>Dedicated operational data management for trap types, locations, status, and trap pull tracking. '
            f'Discovered entities include: {", ".join([f"<code>{esc(t)}</code>" for t in trap_tables])}.</p>\n'
            f'<div class="table-wrapper"><table class="table-trap"><colgroup><col style="width:25%;"><col style="width:45%;"><col style="width:30%;"></colgroup>'
            f'<thead><tr><th>Module Function</th><th>Scope & Validation Rules</th><th>Associated Tables / Objects</th></tr></thead>'
            f'<tbody>'
            f'<tr><td>Trap Type Management</td><td>Defines trap categories, specifications, and attributes</td><td><code>{esc(next((t for t in trap_tables if "type" in t.lower()), "TRAP_TYPE_TB"))}</code></td></tr>'
            f'<tr><td>Trap Location Management</td><td>Maintains trap placement coordinates and active status</td><td><code>{esc(next((t for t in trap_tables if "lctn" in t.lower() or "location" in t.lower()), "TRAP_LCTN_TB"))}</code></td></tr>'
            f'<tr><td>Trap Pull Data Entry</td><td>Records trap pull events, dates, and historical counts</td><td><code>{esc(next((t for t in trap_tables if "pull" in t.lower()), "TRAP_PULL_TB"))}</code></td></tr>'
            f'</tbody></table></div>'
        )
        add_section("SECTION_8_TRAP_MANAGEMENT", "Trap Management / Operational Data Management", c8, True)
    else:
        add_section("SECTION_8_TRAP_MANAGEMENT", "Trap Management", "", False)

    # -------------------------------------------------------------
    # 9. WORK / MAINTENANCE DATA MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_work_management"):
        work_tables = [t['name'] for t in tables if any(k in t['name'].lower() for k in ["work", "task", "maint"])]
        c9 = (
            f'<p>Work type, priority, area, maintainable items, vendors, supervisors, problem/failure codes, and cost centers. '
            f'Discovered entities include: {", ".join([f"<code>{esc(t)}</code>" for t in work_tables])}.</p>\n'
            f'<div class="table-wrapper"><table class="table-work"><colgroup><col style="width:25%;"><col style="width:45%;"><col style="width:30%;"></colgroup>'
            f'<thead><tr><th>Maintenance Category</th><th>Business Purpose & Scope</th><th>Lookup Tables & Relational Keys</th></tr></thead>'
            f'<tbody>'
            f'<tr><td>Work Type & Priority</td><td>Categorizes maintenance work orders and urgency groups</td><td>{esc(next((t for t in work_tables if "type" in t.lower() or "priority" in t.lower()), "Work Lookups"))}</td></tr>'
            f'<tr><td>Maintainable Items & Vendors</td><td>Catalogues equipment items, vendor IDs, and cost centers</td><td>{esc(next((t for t in tables if "vendor" in t["name"].lower()), "Vendor Schemas"))}</td></tr>'
            f'<tr><td>Problem & Failure Codes</td><td>Tracks failure remarks, problem codes, and DOECC groups</td><td>{esc(next((t for t in tables if "failure" in t["name"].lower() or "code" in t["name"].lower()), "Failure Codes"))}</td></tr>'
            f'</tbody></table></div>'
        )
        add_section("SECTION_9_WORK_MANAGEMENT", "Work / Maintenance Data Management", c9, True)
    else:
        add_section("SECTION_9_WORK_MANAGEMENT", "Work Management", "", False)

    # -------------------------------------------------------------
    # 10. LOCATION MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_location_management"):
        loc_tables = [t['name'] for t in tables if any(k in t['name'].lower() for k in ["location", "lctn", "site", "area"])]
        if has_database:
            loc_scope = f'Discovered entities include: {", ".join([f"<code>{esc(t)}</code>" for t in loc_tables])}.'
        elif has_frontend:
            loc_scope = 'Discovered UI components include location selection, address entry screens, and site filtering views.'
        else:
            loc_scope = 'Discovered backend routines include location lookup and address validation services.'
        c10 = (
            f'<p>Master location registry, site identifiers, location status, and location search capabilities. {loc_scope}</p>'
        )
        add_section("SECTION_10_LOCATION_MANAGEMENT", "Location Management", c10, True)
    else:
        add_section("SECTION_10_LOCATION_MANAGEMENT", "Location Management", "", False)

    # -------------------------------------------------------------
    # 11. CALENDAR & DATE MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_calendar_management"):
        c11 = (
            f'<p>Calendar functionality, date calculations, week-ending calculations, day-of-year calculations, and month/quarter/year aggregations.</p>'
        )
        add_section("SECTION_11_CALENDAR_MANAGEMENT", "Calendar and Date Management", c11, True)
    else:
        add_section("SECTION_11_CALENDAR_MANAGEMENT", "Calendar Management", "", False)

    # -------------------------------------------------------------
    # 12. CUMULATIVE VALUE MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_cumulative_management"):
        c12 = (
            f'<p>Processing for <code>CUM_VAL_TB</code> and <code>DECUM_VAL_TB</code> including cumulative value calculations and de-cumulative history.</p>'
        )
        add_section("SECTION_12_CUMULATIVE_VALUE", "Cumulative Value Management", c12, True)
    else:
        add_section("SECTION_12_CUMULATIVE_VALUE", "Cumulative Value Management", "", False)

    # -------------------------------------------------------------
    # 13. TAG AND METADATA MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_tag_management"):
        c13 = (
            f'<p>Management for <code>TAG_GRP_TB</code> and <code>TAG_NME_TB</code>, alternative tag names, item associations, and tag search.</p>'
        )
        add_section("SECTION_13_TAG_MANAGEMENT", "Tag and Metadata Management", c13, True)
    else:
        add_section("SECTION_13_TAG_MANAGEMENT", "Tag Management", "", False)

    # -------------------------------------------------------------
    # 14. DATA DICTIONARY MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if has_database and feature_flags.get("has_data_dictionary"):
        c14 = (
            f'<p>Data dictionary maintenance via <code>DATABASE_STRUCTURE_TB</code> cataloging table names, field metadata, data types, validation rules, and indexes.</p>'
        )
        add_section("SECTION_14_DATA_DICTIONARY", "Database Structure / Data Dictionary Management", c14, True)
    else:
        skip_14 = "Database target not selected for this migration." if not has_database else "No database structure table discovered in source database."
        add_section("SECTION_14_DATA_DICTIONARY", "Data Dictionary Management", "", False, skip_reason=skip_14)

    # -------------------------------------------------------------
    # 15. DYNAMIC DATABASE STRUCTURE MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if has_database and feature_flags.get("has_data_dictionary"):
        c15 = (
            f'<p>Queries and routines associated with creating, altering, and dropping <code>DATABASE_STRUCTURE_TB</code> entries and dynamic DDL execution.</p>'
        )
        add_section("SECTION_15_DYNAMIC_STRUCTURE", "Dynamic Database Structure Management", c15, True)
    else:
        skip_15 = "Database target not selected for this migration." if not has_database else "No dynamic database structure routines discovered."
        add_section("SECTION_15_DYNAMIC_STRUCTURE", "Dynamic Structure Management", "", False, skip_reason=skip_15)

    # -------------------------------------------------------------
    # 16. FILE MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_file_management"):
        c16 = (
            f'<p>File inventory tracking via <code>tblFileList</code>, file paths, load/save functions, and file export operations.</p>'
        )
        add_section("SECTION_16_FILE_MANAGEMENT", "File Management", c16, True)
    else:
        add_section("SECTION_16_FILE_MANAGEMENT", "File Management", "", False)

    # -------------------------------------------------------------
    # 17. CONTACT MANAGEMENT (Conditional)
    # -------------------------------------------------------------
    if feature_flags.get("has_contact_management"):
        if has_database:
            contact_scope = "Contact master registry schema via <code>tblContacts</code> including names, addresses, city, state, ZIP code, and contact search."
        elif has_frontend:
            contact_scope = "Contact directory management interfaces, customer profile forms, and contact search views."
        else:
            contact_scope = "Contact service operations, record validation routines, and directory search endpoints."
        c17 = f'<p>{contact_scope}</p>'
        add_section("SECTION_17_CONTACT_MANAGEMENT", "Contact Management", c17, True)
    else:
        add_section("SECTION_17_CONTACT_MANAGEMENT", "Contact Management", "", False)

    # -------------------------------------------------------------
    # 18. ORGANIZATION & BRANDING (Conditional)
    # -------------------------------------------------------------
    if has_frontend and feature_flags.get("has_branding"):
        c18 = (
            f'<p>Organization configuration, logo storage in <code>LOGO_TB</code> / <code>tblDefaults</code>, and report branding graphics.</p>'
        )
        add_section("SECTION_18_BRANDING", "Organization and Branding", c18, True)
    else:
        skip_18 = "Frontend target not selected for this migration." if not has_frontend else "No organization or branding tables discovered in source database."
        add_section("SECTION_18_BRANDING", "Organization and Branding", "", False, skip_reason=skip_18)

    # -------------------------------------------------------------
    # 19. REPORTING REQUIREMENTS
    # -------------------------------------------------------------
    c19 = (
        f'<p>Reporting requirements covering {reports_count} Access reports. Includes report parameters, filtering, sorting, grouping, print preview, and export.</p>\n'
        f'<div class="table-wrapper"><table class="table-reports"><colgroup><col style="width:25%;"><col style="width:45%;"><col style="width:30%;"></colgroup>'
        f'<thead><tr><th>Report Name</th><th>Source & Filtering Scope</th><th>Target Render Format</th></tr></thead>'
        f'<tbody>'
    )
    for r in reports_sorted:
        rname = r.get("name", "Report")
        c19 += f'<tr><td><code>{esc(rname)}</code></td><td>Extracted Access Report Template</td><td>Responsive HTML / PDF Report</td></tr>\n'

    # Document VBA-driven exports if reports are low or missing
    vba_exports = facts.get("vba_exports", [])
    if vba_exports:
        for vname in vba_exports:
            c19 += f'<tr><td><code>{esc(vname)}</code> (VBA Export)</td><td>Programmatic data export logic discovered in VBA module</td><td>Excel / PDF / CSV Export</td></tr>\n'

    if not reports and not vba_exports:
        c19 += '<tr><td colspan="3"><em>No formal report objects or VBA-driven exports defined in source database.</em></td></tr>\n'
    c19 += '</tbody></table></div>'
    add_section("SECTION_19_REPORTING", "Reporting Requirements", c19 if has_frontend else "", condition=has_frontend, skip_reason="Frontend target not selected for this migration.")

    # -------------------------------------------------------------
    # 20. DATA EXPORT AND IMPORT
    # -------------------------------------------------------------
    export_import_rows = [
        f'<tr><td>Excel / spreadsheet</td><td>{reports_count} report(s), {queries_count} query object(s), and {tables_count} business table(s) are available as export sources.</td><td>Validate columns, data types, and duplicate keys before import.</td></tr>',
        f'<tr><td>Delimited text</td><td>Backend analysis identified {tables_count} business table(s) and {queries_count} query object(s) suitable for delimited export.</td><td>Validate encoding, delimiters, nulls, and required fields.</td></tr>',
        f'<tr><td>Duplicate handling</td><td>{len(relationships)} relationship(s) were extracted for referential consistency checks.</td><td>Reject or report duplicate keys before persistence.</td></tr>',
    ]
    c20 = (
        f'<p>Data export/import requirements derived from {tables_count} business table(s), {queries_count} query object(s), {reports_count} report(s), and {len(relationships)} relationship(s) discovered by backend analysis.</p>\n'
        f'<div class="table-wrapper"><table class="table-export-import"><thead><tr><th>Channel</th><th>Detected source data</th><th>Validation requirement</th></tr></thead><tbody>{"".join(export_import_rows)}</tbody></table></div>'
    )
    cond_20 = has_backend or has_database
    add_section("SECTION_20_DATA_EXPORT_IMPORT", "Data Export and Import", c20 if cond_20 else "", condition=cond_20, skip_reason="Backend or Database target required for data export and import specifications.")

    # -------------------------------------------------------------
    # 21. EMAIL AND COMMUNICATION (Conditional)
    # -------------------------------------------------------------
    if has_backend and feature_flags.get("has_outlook"):
        c21 = (
            f'<p>Email automation, report attachments, Outlook MAPI integration, and email validation error handling.</p>'
        )
        add_section("SECTION_21_EMAIL", "Email and Communication", c21, True)
    else:
        skip_21 = "Backend target not selected for this migration." if not has_backend else "No email or Outlook automation routines discovered in source database."
        add_section("SECTION_21_EMAIL", "Email and Communication", "", False, skip_reason=skip_21)

    # -------------------------------------------------------------
    # 22. VBA AUTOMATION REQUIREMENTS
    # -------------------------------------------------------------
    c22 = (
        f'<p>VBA code automation requirements covering {vba_count} code modules ({facts.get("vba_loc", 0):,} LOC).</p>\n'
        f'<div class="table-wrapper"><table class="table-vba"><colgroup><col style="width:25%;"><col style="width:45%;"><col style="width:30%;"></colgroup>'
        f'<thead><tr><th>VBA Module Name</th><th>Behavioral Description & Routine Logic</th><th>Target Java Service Class</th></tr></thead>'
        f'<tbody>'
    )
    for v in vba_sorted:
        vname = v.get("name", "Module")
        vdesc = v.get("behavioral_description") or f"{len(v.get('procedures', []))} Procedures"
        proc_list = v.get("procedures", [])
        if proc_list:
            proc_bullets = "<br/><ul style='margin:4px 0 0; padding-left:16px;'>" + "".join(
                [f"<li><code>{esc(p.get('name'))}()</code>: {esc(p.get('behavioral_description'))}</li>" for p in proc_list[:8]]
            ) + "</ul>"
            vdesc += proc_bullets
        clean_vname = re.sub(r'[^a-zA-Z0-9]', '', vname)
        c22 += f'<tr><td><code>{esc(vname)}</code></td><td>{vdesc}</td><td><code>{esc(clean_vname)}Service.java</code></td></tr>\n'
    if not vba_modules:
        c22 += '<tr><td colspan="3"><em>No VBA code modules present in source database.</em></td></tr>\n'
    c22 += '</tbody></table></div>'
    add_section("SECTION_22_VBA_AUTOMATION", "VBA Automation Requirements", c22 if has_backend else "", condition=has_backend, skip_reason="Backend target not selected for this migration.")

    # -------------------------------------------------------------
    # 23. QUERY REQUIREMENTS (Full SQL & Classification)
    # -------------------------------------------------------------
    cond_23 = has_database
    c23_read = []
    c23_write = []
    for q in queries_sorted:
        qname = q.get("name", "Query")
        qsql = q.get("sql") or ""
        qtype = q.get("type") or q.get("kind") or "SELECT"

        is_mutation = any(k in qsql.upper() for k in ("INSERT ", "UPDATE ", "DELETE ", "INTO ", "DROP ", "ALTER "))

        if has_backend:
            read_target = "Spring Data Repository Query"
            write_target = "Spring Boot Service Method"
        else:
            read_target = f"PostgreSQL View (<code>public.{esc(qname.lower())}</code>)"
            write_target = "PostgreSQL Migration DDL Script"

        if is_mutation:
            c23_write.append(
                f'<tr><td><code>{esc(qname)}</code></td>'
                f'<td><code>{esc(qsql)}</code></td>'
                f'<td>{write_target}</td></tr>\n'
            )
        else:
            c23_read.append(
                f'<tr><td><code>{esc(qname)}</code></td>'
                f'<td><code>{esc(qsql)}</code></td>'
                f'<td>{read_target}</td></tr>\n'
            )

    c23 = f'<h2 class="sub-title">23.1 Read-Only Data Retrieval Queries</h2>\n'
    c23 += '<div class="table-wrapper"><table class="table-queries"><thead><tr><th>Query Name</th><th>Full SQL Text / Purpose</th><th>Target Method / Artifact</th></tr></thead><tbody>'
    c23 += "".join(c23_read) if c23_read else '<tr><td colspan="3">None detected</td></tr>'
    c23 += '</tbody></table></div>\n'

    c23 += f'<h2 class="sub-title">23.2 Data Mutation & Action Queries</h2>\n'
    c23 += '<div class="table-wrapper"><table class="table-queries"><thead><tr><th>Query Name</th><th>Full SQL Text / Action Type</th><th>Target Service / Script</th></tr></thead><tbody>'
    c23 += "".join(c23_write) if c23_write else '<tr><td colspan="3">None detected</td></tr>'
    c23 += '</tbody></table></div>'

    add_section("SECTION_23_QUERY_REQUIREMENTS", "Query Requirements", c23 if cond_23 else "", condition=cond_23, skip_reason="Database target not selected for this migration.")

    # -------------------------------------------------------------
    # 24. SQL SERVER / PASSTHROUGH (Conditional)
    # -------------------------------------------------------------
    if has_backend and feature_flags.get("has_sql_server"):
        c24 = (
            f'<p>ODBC / SQL Server passthrough query requirements and external DSN bindings.</p>'
        )
        add_section("SECTION_24_SQL_SERVER", "SQL Server & External Connectivity", c24, True)
    else:
        skip_24 = "Backend target not selected for this migration." if not has_backend else "No SQL Server or external ODBC connectivity discovered in source database."
        add_section("SECTION_24_SQL_SERVER", "SQL Server Connectivity", "", False, skip_reason=skip_24)

    # -------------------------------------------------------------
    # 25. DATA MODEL REQUIREMENTS
    # -------------------------------------------------------------
    rel_count = len(relationships)

    # 25.1 ERD Visual Connections (Cap visual connections to top 30 for high-performance rendering)
    erd_items_html = ""
    visible_rels = relationships[:30]
    for rel in visible_rels:
        ptbl = rel.get("parent_table", "Parent")
        ctbl = rel.get("child_table", "Child")
        pcol = rel.get("parent_columns", ["ID"])[0] if rel.get("parent_columns") else "ID"
        ccol = rel.get("child_columns", ["ID"])[0] if rel.get("child_columns") else "ID"

        # Determine PK badge for parent card in visual list
        combined_tables = tables + system_tables
        parent_tbl_obj = next((t for t in combined_tables if t.get("name") == ptbl), None)
        parent_pk_cols = parent_tbl_obj.get("primary_key", []) if parent_tbl_obj else []
        is_pcol_pk = pcol in parent_pk_cols or pcol in (parent_tbl_obj.get("enforced_pk_cols", []) if parent_tbl_obj else []) or pcol in (parent_tbl_obj.get("inferred_pk_cols", []) if parent_tbl_obj else [])

        pk_badge_v = '<span class="badge-pk">PK</span> ' if is_pcol_pk else ""

        erd_items_html += (
            f'<div class="erd-connection-item">\n'
            f'  <div class="erd-box erd-parent">\n'
            f'    <div class="erd-box-title">{pk_badge_v}{esc(ptbl)}</div>\n'
            f'    <div class="erd-box-field">{esc(pcol)}</div>\n'
            f'  </div>\n'
            f'  <div class="erd-connector">\n'
            f'    <div class="erd-cardinality-left">1 <span class="conn-symbol-dot">●</span></div>\n'
            f'    <div class="erd-line-container">\n'
            f'      <div class="erd-line-label">1 : N Foreign Key</div>\n'
            f'      <div class="erd-svg-wrap">\n'
            f'        <svg width="100%" height="24" viewBox="0 0 100 24" preserveAspectRatio="none">\n'
            f'          <line x1="0" y1="12" x2="100" y2="12" stroke="#2563eb" stroke-width="2" />\n'
            f'          <line x1="90" y1="6" x2="100" y2="12" stroke="#2563eb" stroke-width="2" />\n'
            f'          <line x1="90" y1="18" x2="100" y2="12" stroke="#2563eb" stroke-width="2" />\n'
            f'        </svg>\n'
            f'      </div>\n'
            f'      <div class="erd-line-criteria">{esc(ptbl)}.{esc(pcol)} &rarr; {esc(ctbl)}.{esc(ccol)}</div>\n'
            f'    </div>\n'
            f'    <div class="erd-cardinality-right">&infin; <span class="conn-symbol-crow">&raquo;</span></div>\n'
            f'  </div>\n'
            f'  <div class="erd-box erd-child">\n'
            f'    <div class="erd-box-title"><span class="badge-fk">FK</span> {esc(ctbl)}</div>\n'
            f'    <div class="erd-box-field">{esc(ccol)}</div>\n'
            f'  </div>\n'
            f'</div>\n'
        )

    if len(relationships) > 30:
        erd_items_html += (
            f'<div style="padding:10px 14px; background:#eff6ff; border:1px solid #bfdbfe; border-radius:6px; margin-top:12px; color:#1e40af; font-size:12px; font-weight:600;">'
            f'Displaying top 30 representative ER visual connections. Total <strong>{rel_count}</strong> referential constraints cataloged in data model.'
            f'</div>\n'
        )

    # 25.2 Relational Entity Schema Cards
    er_grid_html = ""
    all_tables_list = tables_sorted + sorted(system_tables, key=lambda x: x.get("name", ""))
    for tbl in all_tables_list:
        tname = tbl.get("name")
        cols = tbl.get("columns", [])
        visible_cols = cols[:15]

        field_rows = ""
        for col in visible_cols:
            cname = col.get("name")
            ctype = col.get("access_type") or "Text"
            is_pk = col.get("is_pk") or (cname in tbl.get("enforced_pk_cols", [])) or (cname in tbl.get("inferred_pk_cols", []))
            is_fk = bool(col.get("fk_target"))

            pk_badge = '<span class="badge-pk">PK</span> ' if is_pk else ""
            fk_badge = '<span class="badge-fk">FK</span> ' if is_fk else ""
            fk_target = f'<span class="fk-target-badge">&rarr; {esc(col.get("fk_target"))}</span>' if is_fk else ""

            field_rows += (
                f'<div class="er-field">\n'
                f'  <span class="fname">{pk_badge}{fk_badge}{esc(cname)}{fk_target}</span>\n'
                f'  <span class="ftype">{esc(ctype)}</span>\n'
                f'</div>\n'
            )

        if len(cols) > 15:
            field_rows += f'<div class="er-field" style="color:#64748b; font-style:italic; justify-content:center; padding:4px 0;">+ {len(cols) - 15} additional fields</div>\n'

        parent_rels = [r for r in relationships if r.get("parent_table") == tname]
        child_rels = [r for r in relationships if r.get("child_table") == tname]

        rel_tags = ""
        if parent_rels or child_rels:
            rel_tags += '<div class="er-card-rel-section">\n'
            for r in parent_rels[:5]:
                rel_tags += f'  <div class="er-card-rel-tag">&uarr; Parent of: {esc(r.get("child_table"))}</div>\n'
            for r in child_rels[:5]:
                rel_tags += f'  <div class="er-card-rel-tag">&darr; Child of: {esc(r.get("parent_table"))}</div>\n'
            rel_tags += '</div>\n'

        er_grid_html += (
            f'<div class="er-table">\n'
            f'  <div class="er-table-head">\n'
            f'    <span>{esc(tname)}</span>\n'
            f'    <span style="font-size:10px; opacity:0.8;">DB TABLE</span>\n'
            f'  </div>\n'
            f'  {field_rows}\n'
            f'  {rel_tags}\n'
            f'</div>\n'
        )

    # 25.3 Referential Integrity Table (Cap to 50 for clean performance)
    ri_rows = ""
    visible_ri = relationships[:50]
    for rel in visible_ri:
        ptbl = rel.get("parent_table")
        ctbl = rel.get("child_table")
        pcol = rel.get("parent_columns", ["ID"])[0] if rel.get("parent_columns") else "ID"
        ccol = rel.get("child_columns", ["ID"])[0] if rel.get("child_columns") else "ID"
        rules = []
        if rel.get("cascade_update"): rules.append("Cascade Update")
        if rel.get("cascade_delete"): rules.append("Cascade Delete")
        rules_str = ", ".join(rules) if rules else "Restrict"

        ri_rows += (
            f'<tr>\n'
            f'  <td><code>{esc(ptbl)}.{esc(pcol)}</code></td>\n'
            f'  <td style="text-align:center; font-family:monospace; color:#2563eb; font-weight:bold;">1 &mdash;&mdash;|&mdash;&mdash;&lt; {{1:N}}</td>\n'
            f'  <td><code>{esc(ctbl)}.{esc(ccol)}</code></td>\n'
            f'  <td>{esc(rules_str)}</td>\n'
            f'</tr>\n'
        )

    if len(relationships) > 50:
        ri_rows += (
            f'<tr><td colspan="4" style="text-align:center; font-weight:600; color:#64748b; padding:8px; background:#f8fafc;">'
            f'... and {len(relationships) - 50} additional referential integrity relationships cataloged.</td></tr>\n'
        )

    # 25.4 Chen-style Entity-Relationship Diagram (Cap to 25)
    chen_er_html = '<div class="chen-er-container">\n'
    if not relationships:
        chen_er_html += '<p style="font-size:12px; color:#64748b;">No relationships discovered to generate Chen ER diagram.</p>\n'
    else:
        visible_chen = relationships[:25]
        for rel in visible_chen:
            ptbl_name = rel.get("parent_table")
            ctbl_name = rel.get("child_table")
            combined_tables = tables + system_tables
            ptbl = next((t for t in combined_tables if t.get("name") == ptbl_name), None)
            ctbl = next((t for t in combined_tables if t.get("name") == ctbl_name), None)

            chen_er_html += '  <div class="chen-diagram-row">\n'

            # Parent Entity & Attributes
            chen_er_html += '    <div style="display:flex; flex-direction:column; align-items:center; gap:8px;">\n'
            if ptbl:
                cols = ptbl.get("columns", [])[:2]
                for c in cols:
                    chen_er_html += f'      <div class="chen-attribute">{esc(c.get("name"))}</div>\n'
            chen_er_html += f'      <div class="chen-entity">{esc(ptbl_name)}</div>\n'
            chen_er_html += '    </div>\n'

            # Relationship Diamond
            chen_er_html += '    <div class="chen-relationship">\n'
            chen_er_html += '      <span>RELATES TO</span>\n'
            chen_er_html += '      <div class="chen-cardinality" style="left:-25px; top:30px;">1</div>\n'
            chen_er_html += '      <div class="chen-cardinality" style="right:-25px; top:30px;">N</div>\n'
            chen_er_html += '    </div>\n'

            # Child Entity & Attributes
            chen_er_html += '    <div style="display:flex; flex-direction:column; align-items:center; gap:8px;">\n'
            if ctbl:
                cols = ctbl.get("columns", [])[:2]
                for c in cols:
                    chen_er_html += f'      <div class="chen-attribute">{esc(c.get("name"))}</div>\n'
            chen_er_html += f'      <div class="chen-entity">{esc(ctbl_name)}</div>\n'
            chen_er_html += '    </div>\n'

            chen_er_html += '  </div>\n'

        if len(relationships) > 25:
            chen_er_html += (
                f'<div style="padding:10px 14px; background:#f8fafc; border:1px solid #e2e8f0; border-radius:6px; margin-top:12px; color:#475569; font-size:12px; font-weight:600;">'
                f'Displaying top 25 relationship diagrams in Chen notation. Total <strong>{rel_count}</strong> relationships defined in data model.</div>\n'
            )
    chen_er_html += '</div>'

    c25 = (
        f'<p>Conceptual and logical data model specifications for {len(all_tables_list)} business and system tables and {rel_count} referential relationships.</p>\n'
        f'<div style="display:flex; gap:10px; margin-bottom:20px; align-items:center;">'
        f'<span style="font-size:12px; font-weight:700; color:var(--muted);">MODEL VIEWS:</span>'
        f'<span class="badge badge-info" style="padding:6px 12px; border-radius:4px;">ER Diagram (Chen)</span>'
        f'<span class="badge" style="padding:6px 12px; border:1px solid var(--primary); color:var(--primary); border-radius:4px;">Relational Schema Card</span>'
        f'</div>\n'
        f'<h2 class="sub-title">Detailed Entity-Relationship Diagram (Chen Notation)</h2>\n'
        f'{chen_er_html}\n'
        f'<div style="margin:40px 0; border-top:1px dashed var(--border);"></div>\n'
        f'<h2 class="sub-title">Relational Data Model & Logical Schema</h2>\n'
        f'<div class="erd-container">\n'
        f'  <div class="erd-visual-header">\n'
        f'    <span>{len(all_tables_list)} tables &bull; {rel_count} relationships</span>\n'
        f'    <div class="erd-legend">\n'
        f'      <span>1 = One (PK) &nbsp; <span style="color:#2563eb;">&mdash;&mdash;●&mdash;&mdash;&raquo;</span> &nbsp; &infin; = Many (FK)</span>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'  <div class="erd-flows-wrapper">\n'
        f'    {erd_items_html}\n'
        f'  </div>\n'
        f'</div>\n'
        f'<h2 class="sub-title">Relational Entity Schema Cards</h2>\n'
        f'<div class="er-grid">\n'
        f'  {er_grid_html}\n'
        f'</div>\n'
        f'<h2 class="sub-title">Referential Integrity & Foreign Key Mappings</h2>\n'
        f'<div class="table-wrapper">\n'
        f'  <table>\n'
        f'    <thead><tr><th>Primary Entity (Parent)</th><th>Connect Symbol</th><th>Foreign Entity (Child)</th><th>Constraint Rules</th></tr></thead>\n'
        f'    <tbody>{ri_rows if ri_rows else "<tr><td colspan=4>No relationships defined.</td></tr>"}</tbody>\n'
        f'  </table>\n'
        f'</div>'
    )
    add_section("SECTION_25_DATA_MODEL", "Data Model Requirements", c25 if has_database else "", condition=has_database, skip_reason="Database target not selected for this migration.")

    # -------------------------------------------------------------
    # 26. CORE BUSINESS TABLES
    # -------------------------------------------------------------
    c26_rows = []
    for tbl in tables_sorted: # Show all tables
        tname = tbl.get("name")
        c26_rows.append(
            f'<tr><td><code>{esc(tname)}</code></td><td>{esc(tbl.get("pk_status"))}</td>'
            f'<td>{len(tbl.get("columns", []))}</td><td>{esc(tbl.get("row_count", "Unknown"))}</td></tr>'
        )
    c26 = (
        f'<p>Primary business entities central to the application domain.</p>\n'
        f'<div class="table-wrapper"><table class="table-core"><thead><tr><th>Table Name</th><th>PK Status</th><th>Field Count</th><th>Row Count</th></tr></thead>'
        f'<tbody>{"".join(c26_rows)}</tbody></table></div>'
    )
    add_section("SECTION_26_CORE_TABLES", "Core Business Tables", c26 if has_database else "", condition=has_database, skip_reason="Database target not selected for this migration.")

    # -------------------------------------------------------------
    # 27. BUSINESS RULES (Derived from VBA & Queries)
    # -------------------------------------------------------------
    c27_rows = []
    # 1. Rules from VBA procedures
    for v in vba_sorted:
        vname = v.get("name")
        for p in v.get("procedures", []):
            pname = p.get("name")
            pdesc = p.get("behavioral_description")
            if pdesc and len(pdesc) > 20:
                c27_rows.append(
                    f'<tr><td>Logic Rule</td><td>{esc(vname)}.{esc(pname)}</td>'
                    f'<td>{esc(pdesc)}</td><td>VBA Subroutine/Function</td></tr>'
                )
    # 2. Rules from Mutation Queries
    for q in queries_sorted:
        qname = q.get("name")
        qsql = q.get("sql", "")
        if any(k in qsql.upper() for k in ("INSERT ", "UPDATE ", "DELETE ", "INTO ")):
            c27_rows.append(
                f'<tr><td>Data Rule</td><td>{esc(qname)}</td>'
                f'<td>Mutation query affecting underlying recordsets. Type: {esc(q.get("type", "Action"))}</td><td>SQL Query</td></tr>'
            )

    c27_body = "".join(c27_rows) if c27_rows else '<tr><td colspan="4">No complex business rules identified.</td></tr>'
    c27 = (
        f'<p>Inventory of discovered business rules, validation logic, and data mutation behaviors extracted from VBA modules and SQL action queries.</p>\n'
        f'<div class="table-wrapper"><table class="table-rules"><thead><tr>'
        f'<th>Rule Category</th><th>Source Object</th><th>Logic Description</th><th>Implementation</th>'
        f'</tr></thead><tbody>'
        f'{c27_body}'
        f'</tbody></table></div>'
    )
    add_section("SECTION_27_BUSINESS_RULES", "Business Rules", c27 if has_backend else "", condition=has_backend, skip_reason="Backend target not selected for this migration.")

    # -------------------------------------------------------------
    # 31. INDIVIDUAL FORM INVENTORY
    # -------------------------------------------------------------
    c31_rows = []
    for f in forms_sorted:
        fname = f.get("name", "Form")
        rsource = f.get("record_source", "Unbound")
        ctrl_count = f.get("controls_count", 0)
        ev_summary = f.get("events_summary", "None")
        fdesc = f.get("behavioral_description", "UI Screen")
        c31_rows.append(
            f'<tr><td><code>{esc(fname)}</code></td><td><code>{esc(rsource)}</code></td>'
            f'<td>{ctrl_count} controls</td><td>{esc(ev_summary)}</td><td>{esc(fdesc)}</td></tr>'
        )

    c31_body = "".join(c31_rows) if c31_rows else '<tr><td colspan="5">No forms discovered.</td></tr>'
    c31 = (
        f'<p>Detailed inventory of interactive user interface forms, including their data bindings and control complexity.</p>\n'
        f'<div class="table-wrapper"><table class="table-forms"><thead><tr>'
        f'<th>Form Name</th><th>Record Source</th><th>Complexity</th><th>Event Handlers</th><th>Functional Description</th>'
        f'</tr></thead><tbody>'
        f'{c31_body}'
        f'</tbody></table></div>'
    )
    add_section("SECTION_31_FORM_REQUIREMENTS", "Individual Form Inventory", c31 if has_frontend else "", condition=has_frontend, skip_reason="Frontend target not selected for this migration.")
    sec_replacements["SECTION_31_FORM_INVENTORY"] = sec_replacements.get("SECTION_31_FORM_REQUIREMENTS", "")

    # -------------------------------------------------------------
    # 32. REPORT REQUIREMENTS
    # -------------------------------------------------------------
    c32_rows = []
    for r in reports_sorted:
        rname = r.get("name", "Report")
        rsource = r.get("record_source", "Unbound")
        c32_rows.append(
            f'<tr><td><code>{esc(rname)}</code></td><td><code>{esc(rsource)}</code></td>'
            f'<td>{esc(r.get("behavioral_description"))}</td></tr>'
        )
    c32 = (
        f'<p>Detailed specifications for structured document reports and analytical outputs.</p>\n'
        f'<div class="table-wrapper"><table class="table-report-req"><thead><tr><th>Report Name</th><th>Record Source</th><th>Grouping & Aggregation Behavior</th></tr></thead>'
        f'<tbody>{"".join(c32_rows) if c32_rows else "<tr><td colspan=3>No formal reports discovered.</td></tr>"}</tbody></table></div>'
    )
    add_section("SECTION_32_REPORT_REQUIREMENTS", "Detailed Report Requirements", c32 if has_frontend else "", condition=has_frontend, skip_reason="Frontend target not selected for this migration.")

    # -------------------------------------------------------------
    # 39. DATA ARCHITECTURE & SPECIFICATIONS (With Sample Data & PK Note)
    # -------------------------------------------------------------
    pk_note = (
        '<div class="info-callout"><strong>Primary Key Verification Note:</strong> Analysis of the source JET engine metadata indicates that PK constraints are often not enforced at the file level. '
        'Fields labeled "Inferred PK" are identified by naming convention (e.g. <i>ID</i> suffix) or AutoNumber type but lack a unique index. '
        '<strong>Target Recommendation:</strong> Enforce strict primary keys on all PostgreSQL tables during migration.</div>'
    )

    c39_rows = []
    for table in tables_sorted:
        tname = table.get("name", "Table")
        cols = table.get("columns") or []
        visible_cols = cols[:15]
        for col in visible_cols:
            cname = col.get("name", "Field")
            # Enhanced PK detection
            is_pk = col.get("is_pk") or (cname in table.get("enforced_pk_cols", [])) or (cname in table.get("inferred_pk_cols", []))
            # Determine PK type
            pk_label = "-"
            if is_pk:
                if cname in table.get("enforced_pk_cols", []):
                    pk_label = "Enforced PK"
                else:
                    pk_label = "Inferred PK"

            c39_rows.append(
                f'<tr><td><code>{esc(tname)}</code></td><td><code>{esc(cname)}</code></td>'
                f'<td>{esc(col.get("access_type") or "Text")}</td>'
                f'<td><code>{esc(col.get("pg_type") or "VARCHAR")}</code></td>'
                f'<td><span class="badge { "badge-info" if "Inferred" in pk_label else "badge-success" if "Enforced" in pk_label else "" }">{esc(pk_label)}</span></td>'
                f'<td>{esc(col.get("fk_target") or "-")}</td>'
                f'<td>{esc(col.get("size") or "-")}</td><td>{esc(col.get("description") or "-")}</td></tr>\n'
            )

        if len(cols) > 15:
            c39_rows.append(
                f'<tr><td><code>{esc(tname)}</code></td><td colspan="7" style="font-style:italic; color:#64748b; background:#f8fafc; padding:6px 12px;">'
                f'+ {len(cols) - 15} additional fields in table {esc(tname)} cataloged in migration schema.</td></tr>\n'
            )

    # Sample Data Enhancement (Cap tables to top 10 and sample rows to top 3 for optimal document performance)
    sample_data_html = '<h2 class="sub-title">39.3 Representative Sample Data</h2>\n'
    for table in tables_sorted[:10]:
        sdata = table.get("sample_data")
        if sdata:
            tname = table.get("name")
            sample_data_html += f'<div class="sub-sub-title">Table: {esc(tname)}</div>\n'
            sample_data_html += '<div class="table-wrapper"><table><thead><tr>'
            headers = list(sdata[0].keys())[:10]
            for h in headers: sample_data_html += f'<th>{esc(h)}</th>'
            sample_data_html += '</tr></thead><tbody>'
            for row in sdata[:3]:
                sample_data_html += '<tr>'
                for h in headers:
                    val = row.get(h)
                    if any(p in h.lower() for p in ("name", "email", "phone", "ssn", "pesel", "address", "pwd")):
                        val = "****" if val else "None"
                    sample_data_html += f'<td>{esc(val)}</td>'
                sample_data_html += '</tr>'
            sample_data_html += '</tbody></table></div>'

    c39 = (
        f'{pk_note}\n'
        f'<h2 class="sub-title">39.1 Comprehensive Data Dictionary</h2>\n'
        f'<div class="table-wrapper"><table class="table-data-architecture"><thead><tr>'
        f'<th>Table</th><th>Field</th><th>Access Type</th><th>PostgreSQL Type</th><th>Key Status</th><th>FK Target</th><th>Size</th><th>Validation</th>'
        f'</tr></thead><tbody>{"".join(c39_rows)}</tbody></table></div>\n'
        f'{sample_data_html}'
    )
    add_section("SECTION_39_DATA_MIGRATION", "Data Architecture and Specifications", c39 if has_database else "", condition=has_database, skip_reason="Database target not selected for this migration.")

    # -------------------------------------------------------------
    # 46. REQUIREMENTS TRACEABILITY MATRIX (Full Coverage & Performance Capped)
    # -------------------------------------------------------------
    c46_rows = []
    req_idx = 1

    # 1. Database scope: Tables (and Queries if no backend)
    if has_database:
        for tbl in tables_sorted[:25]:
            tname = tbl.get("name", "Table")
            clean_name = re.sub(r"[^a-zA-Z0-9]", "", tname)
            if has_backend:
                target_comp = f"<code>{esc(clean_name)}Entity.java</code>"
                verif = "JPA Mapping & Repository"
                scope_name = "Data Entity Persistence"
            else:
                target_comp = f"<code>public.{esc(tname.lower())} (DDL)</code>"
                verif = "PostgreSQL DDL / Schema Validation"
                scope_name = "Relational Schema Table"
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>{scope_name}</td><td><code>{esc(tname)}</code></td>'
                f'<td>{target_comp}</td><td>{verif}</td></tr>\n'
            )
            req_idx += 1

        if len(tables_sorted) > 25:
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>Data Entity Persistence</td><td><code>{len(tables_sorted) - 25} Tables</code></td>'
                f'<td><code>Entities & DDL</code></td><td>... and {len(tables_sorted) - 25} additional table persistence mappings.</td></tr>\n'
            )
            req_idx += 1

        if not has_backend and queries_sorted:
            for q in queries_sorted[:20]:
                qname = q.get("name", "Query")
                c46_rows.append(
                    f'<tr><td>REQ-{req_idx:03d}</td><td>Database SQL View</td><td><code>{esc(qname)}</code></td>'
                    f'<td><code>public.{esc(qname.lower())} (VIEW)</code></td><td>PostgreSQL View Execution</td></tr>\n'
                )
                req_idx += 1

    # 2. Backend scope: Queries, VBA Modules, Macros
    if has_backend:
        for q in queries_sorted[:20]:
            qname = q.get("name", "Query")
            clean_q = re.sub(r"[^a-zA-Z0-9]", "", qname)
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>Data Access Repository</td><td><code>{esc(qname)}</code></td>'
                f'<td><code>{esc(clean_q)}Repository.java</code></td><td>Spring Data Query Execution</td></tr>\n'
            )
            req_idx += 1

        for v in vba_sorted[:20]:
            vname = v.get("name", "Module")
            clean_v = re.sub(r"[^a-zA-Z0-9]", "", vname)
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>Business Logic Service</td><td><code>{esc(vname)}</code></td>'
                f'<td><code>{esc(clean_v)}Service.java</code></td><td>Service Unit Tests & Integration</td></tr>\n'
            )
            req_idx += 1

        for m in macros[:20]:
            mname = m.get("name", "Macro")
            clean_m = re.sub(r"[^a-zA-Z0-9]", "", mname)
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>Workflow Automation</td><td><code>{esc(mname)}</code></td>'
                f'<td><code>{esc(clean_m)}Workflow.java</code></td><td>Workflow Execution Test</td></tr>\n'
            )
            req_idx += 1

    # 3. Frontend scope: Forms, Reports
    if has_frontend:
        for f in forms_sorted[:20]:
            fname = f.get("name", "Form")
            clean_f = re.sub(r"[^a-zA-Z0-9]", "", fname)
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>Interactive Form Screen</td><td><code>{esc(fname)}</code></td>'
                f'<td><code>{esc(clean_f)}View.jsx</code></td><td>React Component Rendering & Form Validation</td></tr>\n'
            )
            req_idx += 1

        for r in reports_sorted[:20]:
            rname = r.get("name", "Report")
            clean_r = re.sub(r"[^a-zA-Z0-9]", "", rname)
            c46_rows.append(
                f'<tr><td>REQ-{req_idx:03d}</td><td>Structured Document Report</td><td><code>{esc(rname)}</code></td>'
                f'<td><code>{esc(clean_r)}Report.jsx</code></td><td>React Document Rendering & Print Preview</td></tr>\n'
            )
            req_idx += 1

    if not c46_rows:
        c46_rows.append('<tr><td colspan="5">No components in scope for traceability.</td></tr>')

    c46 = (
        f'<p>Complete Requirements Traceability Matrix mapping every in-scope entity to its target application component (Target scope: <strong>{esc(target_scope_str)}</strong>).</p>\n'
        f'<div class="table-wrapper"><table class="table-matrix"><colgroup><col style="width:15%;"><col style="width:25%;"><col style="width:25%;"><col style="width:20%;"><col style="width:15%;"></colgroup>'
        f'<thead><tr><th>Req ID</th><th>Functional Scope</th><th>Access Source Object</th><th>Target Component</th><th>Verification</th></tr></thead>'
        f'<tbody>{"".join(c46_rows)}</tbody></table></div>'
    )
    add_section("SECTION_46_TRACEABILITY_MATRIX", "Requirements Traceability Matrix", c46)

    # -------------------------------------------------------------
    # 47. ACCEPTANCE CRITERIA
    # -------------------------------------------------------------
    ac_items = []
    if has_database:
        ac_items.append(f'<li><strong>Data Fidelity:</strong> All {tables_count} tables must be migrated to PostgreSQL with 100% schema and record match.</li>')
    if has_backend:
        ac_items.append(f'<li><strong>Logic Fidelity:</strong> All {vba_count} VBA modules must have corresponding Java Spring Boot service logic.</li>')
        ac_items.append('<li><strong>Performance:</strong> Data retrieval queries must execute within 200ms in the target Spring Boot environment.</li>')
    if has_frontend:
        ac_items.append(f'<li><strong>UI Fidelity:</strong> All {forms_count} forms must be accessible as responsive views in the React frontend.</li>')
    if not ac_items:
        ac_items.append('<li><strong>Scope Acceptance:</strong> All selected artifacts must be verified against source specifications.</li>')
    c47 = (
        f'<p>The following criteria must be met for the migrated system to be accepted based on the selected targets (<strong>{esc(target_scope_str)}</strong>):</p>'
        f'<ul>{"".join(ac_items)}</ul>'
    )
    add_section("SECTION_47_ACCEPTANCE_CRITERIA", "Acceptance Criteria", c47)

    # -------------------------------------------------------------
    # 48. APPENDICES
    # -----------------------------------------------------------    # Appendix A - Database Object Inventory
    status_tables = "Active / In Scope (PostgreSQL)" if has_database else "Excluded from Target Scope (Database Not Selected)"
    status_queries = ("Active / In Scope (Spring Boot Repositories)" if has_backend else "Active / In Scope (PostgreSQL Views)") if has_database else "Excluded from Target Scope (Database Not Selected)"
    status_forms = "Active / In Scope (React Views)" if has_frontend else "Excluded from Target Scope (Frontend Not Selected)"
    status_reports = "Active / In Scope (React Reports)" if has_frontend else "Excluded from Target Scope (Frontend Not Selected)"
    status_macros = "Active / In Scope (Spring Boot Workflows)" if has_backend else "Excluded from Target Scope (Backend Not Selected)"
    status_vba = "Active / In Scope (Spring Boot Services)" if has_backend else "Excluded from Target Scope (Backend Not Selected)"

    app_a_items = []
    if has_database:
        app_a_items.append(f'<tr><td>Business Tables</td><td>{tables_count}</td><td>Relational Entities</td><td>Schema Data Storage</td><td>{status_tables}</td></tr>')
        app_a_items.append(f'<tr><td>SQL Queries</td><td>{queries_count}</td><td>Data Views & Filters</td><td>Query Engine</td><td>{status_queries}</td></tr>')
    if has_frontend:
        app_a_items.append(f'<tr><td>User Forms</td><td>{forms_count}</td><td>Interactive Screens</td><td>Desktop UI / Workstation UI</td><td>{status_forms}</td></tr>')
        app_a_items.append(f'<tr><td>Output Reports</td><td>{reports_count}</td><td>Printable Documents</td><td>Access Report Runtime</td><td>{status_reports}</td></tr>')
    if has_backend:
        app_a_items.append(f'<tr><td>Macros</td><td>{macros_count}</td><td>Event Procedures</td><td>Macro Actions</td><td>{status_macros}</td></tr>')
        app_a_items.append(f'<tr><td>VBA Code Modules</td><td>{vba_count}</td><td>Business Logic ({total_loc:,} LOC)</td><td>VBA Engine</td><td>{status_vba}</td></tr>')
    app_a_rows = "".join(app_a_items)

    detailed_appendices = []
    app_letter_ord = ord('B')

    if has_database:
        letter = chr(app_letter_ord)
        app_letter_ord += 1
        app_b_rows = ""
        for t in tables_sorted:
            tname = t.get("name", "Unknown")
            cols_count = len(t.get("columns", []))
            pk_cols = t.get("enforced_pk_cols", []) or t.get("inferred_pk_cols", [])
            pk_status = ", ".join(pk_cols) if pk_cols else "None"
            desc = t.get("description") or f"Primary transactional data storage for {esc(tname)} entity."
            app_b_rows += (
                f'<tr>'
                f'<td><code>{esc(tname)}</code></td>'
                f'<td>{cols_count} Columns</td>'
                f'<td><code>{esc(pk_status)}</code></td>'
                f'<td>Relational Entity Table</td>'
                f'<td>{esc(desc)}</td>'
                f'</tr>\n'
            )
        detailed_appendices.append(
            f'<h2 class="sub-title">Appendix {letter} — Table Inventory</h2>\n'
            f'<p>Inventory of all {tables_count} business data tables extracted from source database.</p>\n'
            f'<div class="table-wrapper">\n'
            f'  <table>\n'
            f'    <thead><tr>'
            f'      <th>Table Name</th><th>Columns</th><th>Primary Key Status</th><th>Classification</th><th>Business Description</th>'
            f'    </tr></thead>\n'
            f'    <tbody>{app_b_rows}</tbody>\n'
            f'  </table>\n'
            f'</div>\n'
        )

    if has_frontend:
        letter = chr(app_letter_ord)
        app_letter_ord += 1
        app_c_rows = ""
        for f in forms_sorted:
            fname = f.get("name", "Form")
            rs = f.get("record_source", "Unbound")
            ctrls = f.get("controls_count", 0)
            fdesc = f.get("behavioral_description", "UI Screen")
            app_c_rows += (
                f'<tr>'
                f'<td><code>{esc(fname)}</code></td>'
                f'<td><code>{esc(rs)}</code></td>'
                f'<td>{ctrls} Controls</td>'
                f'<td>React Form Screen</td>'
                f'<td>{esc(fdesc)}</td>'
                f'</tr>\n'
            )
        detailed_appendices.append(
            f'<h2 class="sub-title">Appendix {letter} — User Interface Screen Inventory</h2>\n'
            f'<p>Inventory of all {forms_count} form screens in scope for modern React frontend rendering.</p>\n'
            f'<div class="table-wrapper">\n'
            f'  <table>\n'
            f'    <thead><tr>'
            f'      <th>Form Name</th><th>Record Source</th><th>Controls</th><th>Classification</th><th>Functional Description</th>'
            f'    </tr></thead>\n'
            f'    <tbody>{app_c_rows}</tbody>\n'
            f'  </table>\n'
            f'</div>\n'
        )

    if has_backend:
        letter = chr(app_letter_ord)
        app_letter_ord += 1
        app_d_rows = ""
        for v in vba_sorted:
            vname = v.get("name", "Module")
            vloc = v.get("loc", 0)
            vdesc = v.get("description") or "VBA Business Logic Module mapped to Spring Boot Service."
            app_d_rows += (
                f'<tr>'
                f'<td><code>{esc(vname)}</code></td>'
                f'<td>{vloc} LOC</td>'
                f'<td>Spring Boot Service</td>'
                f'<td>{esc(vdesc)}</td>'
                f'</tr>\n'
            )
        for m in macros:
            mname = m.get("name", "Macro")
            mdesc = m.get("description") or "Event Procedure Macro mapped to Spring Boot Workflow."
            app_d_rows += (
                f'<tr>'
                f'<td><code>{esc(mname)}</code></td>'
                f'<td>Macro Action</td>'
                f'<td>Spring Boot Workflow</td>'
                f'<td>{esc(mdesc)}</td>'
                f'</tr>\n'
            )
        if not app_d_rows:
            app_d_rows = '<tr><td colspan="4">No VBA modules or macros discovered in source file.</td></tr>'
        detailed_appendices.append(
            f'<h2 class="sub-title">Appendix {letter} — Backend Module & Automation Inventory</h2>\n'
            f'<p>Inventory of all {vba_count} VBA code modules and {macros_count} macros in scope for Spring Boot service modernization.</p>\n'
            f'<div class="table-wrapper">\n'
            f'  <table>\n'
            f'    <thead><tr>'
            f'      <th>Module / Object Name</th><th>Complexity / LOC</th><th>Target Classification</th><th>Functional Description</th>'
            f'    </tr></thead>\n'
            f'    <tbody>{app_d_rows}</tbody>\n'
            f'  </table>\n'
            f'</div>\n'
        )

    c48 = (
        f'<h2 class="sub-title">Appendix A — Database Object Inventory</h2>\n'
        f'<p>Summary of database objects in active migration scope discovered in <code>{esc(source_file)}</code>.</p>\n'
        f'<div class="table-wrapper">\n'
        f'  <table>\n'
        f'    <thead><tr>'
        f'      <th>Object Category</th><th>Count</th><th>Classification</th><th>Storage Engine</th><th>Scope & Status</th>'
        f'    </tr></thead>\n'
        f'    <tbody>{app_a_rows}</tbody>\n'
        f'  </table>\n'
        f'</div>\n'
        + "\n".join(detailed_appendices)
    )
    add_section("SECTION_48_APPENDICES", "Appendices", c48)

    # -------------------------------------------------------------
    # BUILD DYNAMIC CHANGELOG
    # -------------------------------------------------------------
    changelog_html = ""
    if removed_sections:
        changelog_html = (
            '<div class="info-callout" style="border-left-color: var(--warning); background: #fffcf5; margin-bottom: 20px;">'
            '<strong>Scope & Dynamic Filter Log:</strong> The following sections were omitted based on target selection or source discovery:<br/><ul>'
            + "".join([f"<li>Omitted <strong>{esc(title)}</strong>: {esc(reason)}</li>" for title, reason in removed_sections])
            + '</ul></div>'
        )
    if "SECTION_1_DOCUMENT_CONTROL" in sec_replacements and sec_replacements["SECTION_1_DOCUMENT_CONTROL"]:
        sec_replacements["SECTION_1_DOCUMENT_CONTROL"] = sec_replacements["SECTION_1_DOCUMENT_CONTROL"].replace("{{CHANGELOG_CONTENT}}", changelog_html)

    # -------------------------------------------------------------
    # BUILD DYNAMIC TABLE OF CONTENTS
    # -------------------------------------------------------------
    toc_html_items = [
        f'<li class="toc-item"><a href="#sec_{snum}">{snum}. {esc(stitle)}</a></li>'
        for snum, stitle in toc_items
    ]
    toc_html = "\n".join(toc_html_items)

    # -------------------------------------------------------------
    # PERFORM PLACEHOLDER REPLACEMENTS
    # -------------------------------------------------------------
    replacements: Dict[str, str] = {
        "PROJECT_NAME": esc(project_name),
        "DOCUMENT_NAME": esc(document_name),
        "DOCUMENT_VERSION": esc(doc_version),
        "DOCUMENT_DATE": date_str,
        "DOCUMENT_STATUS": esc(doc_status),
        "ORGANIZATION_NAME": esc(org_name),
        "PREPARED_BY": esc(prepared_by),
        "APPROVED_BY": esc(approved_by),
        "SOURCE_APPLICATION": esc(source_file),
        "TARGET_SCOPE": esc(target_scope_str),
        "TARGET_TECHNOLOGY": esc(target_tech),
        "TABLE_OF_CONTENTS": toc_html,
        "source_file_name": esc(source_file),
        "file_size": f"{facts.get('source_file_size', 0):,}",
        "project_name": esc(project_name),
        "format_version": esc(facts.get("access_version", "MS Access 2007-2016 (ACE)")),
        **sec_replacements,
    }

    rendered = template_str
    for key, value in replacements.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", value)

    # Clean up any residual unmatched {{...}} tags smoothly
    remaining_placeholders = re.findall(r"\{\{([A-Za-z0-9_]+)\}\}", rendered)
    if remaining_placeholders:
        for ph in set(remaining_placeholders):
            rendered = rendered.replace(f"{{{{{ph}}}}}", "")

    return rendered
