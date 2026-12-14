# Architecture

## Permanent principles

PySide6, native Signals & Slots, explicit wiring, concrete dependencies. No event bus, registry, singleton, service locator, auto-registration, reflection, dependency injection framework, or speculative abstraction. Synchronous processing unless a measured problem and an explicit decision justify otherwise. Preserve Qt object lifetimes, avoid signal loops and stale state.

## Current architecture

- app/main.py: explicit composition of QApplication (Fusion), MainWindow, and Orchestrator; application identity and lifetimes are guaranteed. Importing must not start the event loop.
- app/main_window.py: widget assembly, layout, and lifetime management; no business operations.
- app/widgets/: FilePanel, interactive PDFViewer, ActionsPanel, LabelPreview, NotificationBanner. Semantic public APIs, event/request signals, local internal connections. No orchestrator imports or coordination through imports between widgets. PDFViewer owns its pointer mode, with an exclusive button group declared in its Designer form. Label Preview owns its independent inspection mode.
- app/orchestrator.py: cross-component connections, operation coordination, and result/error handling. A drop in the PDF viewport or Label Preview emits a document-selection request; neither widget imports or calls another widget. The orchestrator validates the candidate, FilePanel adds or selects its row, and the normal file selection signal drives loading.
- app/pdf.py and app/label.py: PDF rendering, detection, transformation, and export independent of Qt. Downloads resolution and notifications remain outside pure logic.
- State: one authoritative owner for document/page/crop/rotation, held by the orchestrator or a concrete state object; widgets are responsible only for their representation and transient interactions. File list stored in Qt model data, with no parallel list. Displayed page number synchronized without signal loops (QSignalBlocker if necessary). Atomic invalidation on changes and errors.

## Target architecture (not yet implemented)

### Services

Introduce app/services/ with PdfService (opening, validation, page count, rendering), LabelService (detection, cropping, rotation, generation), and ExportService (destination, naming, writing). Inject concrete services explicitly from main.py; no widgets or notifications in services. Return results or raise exceptions handled by the orchestrator. Retain useful pure functions and avoid wrappers without responsibilities. Resolve the Downloads path at the Qt boundary and pass it to the service; use explicit clock/path inputs where useful for tests. The orchestrator coordinates without reimplementing operations.

### Presentation

- app/ui/: native Qt Designer .ui files, the source of truth for layouts and controls of MainWindow, FilePanel, PDFViewer, ActionsPanel, and NotificationBanner; other simple surfaces where appropriate. Custom drawing surfaces remain in Python and are integrated into layouts.
- app/styles/: external QSS, notably default.qss; preserve the existing appearance. Custom drawing colors may remain in painting primitives when QSS does not cover them.
- Python code-behind: graphical interactions, signals, public methods, and representation synchronization. No duplication of declarative layouts or business logic.
- Static generation with pyside6-uic, reproducible through uv, with generated classes tracked in the repository and never edited manually. End users need neither Qt Designer nor a generation step. Verify that generated classes are up to date and include required resources in the wheel. No dynamic QUiLoader or new dependency.
- Development tooling lives in scripts/: compile_ui.py compiles all UI definitions reproducibly, and generate_icon.py replaces the root generate_assets.py while preserving the icon output. Cover handwritten scripts with quality checks; isolate generated code from handwritten-code lint rules only where necessary. Neither script runs at application startup.
- Preserve the invariants in functional.md, existing tests, and design; no intentional functional or visual changes.

## Artwork integration

Keep reference artwork immutable under assets/references. Package only required runtime artwork and attribution with the application. Each viewport owns its own presentation-only compositing; no artwork or opacity state enters services, orchestration, crop or export. Use existing Qt painting and resource loading patterns, with explicit resource paths independent of working directory.

## Verification

Pure PDF/label/service tests, widget tests, and workflow integration tests, including transitions, errors, invalidation, coordinates, exclusive export, preview/export consistency, and Qt object lifetimes. Quality checks according to AGENTS.md; do not weaken rules to hide defects. Verify packaging and offscreen Qt startup. Separate native Windows validation is still pending.

## Configuration persistence

Use a small explicit JSON configuration store in app/settings.py, independent of Qt and injected at composition. Keep persistence, validation and atomic writes out of widgets and orchestration. Resolve the checkout-relative conf/config.json path independently of the working directory; support explicit path injection for tests and report unsupported or unwritable deployment locations without silently writing elsewhere. No registry access or migration.
