# eMS — Engineering Master System

**3.7.0** — Windows desktop application.

## v3.7.0 — Project Intelligence (pilot)
- Overview provides Portfolio Dashboard (existing project counts, status distribution, phase, deadlines and customer filter) and Project Intelligence. From the Projects inspector, choose Project Dashboard to drill into a project.
- Master Schedule creates a separate eMS_Master_Schedule.json in the existing Master Timeline / Planning directory. Add named tasks, phases, Cells/Stations, owners, planned start/finish and positive relative weights. Existing project files and the original Excel timeline are not overwritten or imported automatically.
- Record progress explicitly for every task and date. Saved observations are cumulative task-completion percentages (0–100), not timesheet data. The first observation locks task baseline dates and weights. Append observations in order, or confirm a correction to the latest same-date record. Earlier observations cannot be changed. There is no re-baseline workflow in this pilot.
- Weighted planned progress assumes linear calendar-day completion per task; actual progress uses the latest recorded observation, not estimated task status. S-Curve shows the baseline and dated observations only. Deadline watch uses the latest observation date. Gantt shows planned dates, not actual duration or critical path.
- Commissioning matrix aggregates recorded site tasks by Cell/Station and phase: missing data is unknown, not zero or approval. It is not a safety or SAT verification. Punch charts read the existing Site Collaboration register; unavailable registers display unknown, not zero.
- Native Qt charts, no browser runtime. Files use guarded atomic writes and optimistic fingerprints on one filesystem; offline concurrent sync still requires manual coordination. User guide PDFs are retained; this README and release notes describe the pilot workflow.

## v3.6.0 — Modern workspace and update center
- A refreshed graphite header, light module navigation, cooler canvas, consistent rounded controls, and a redesigned Folder Standards workspace preserve the original eMS orange identity and folder profiles.
- Notifications checks GitHub's latest stable release at startup and hourly while eMS is open. Read the release notes, installed/latest version, release date and package size. A banner and unread badge appear for an unseen newer version. Failed checks do not imply that eMS is up to date.
- Download is opt-in; the EXE is checked against its published SHA-256. Install and restart requires a separate explicit confirmation and keeps a backup of the previous binary. Remind me tomorrow pauses the alert for 24 hours; Skip this version suppresses alerts only for that version. Choices are saved locally in existing settings. The portable edition opens GitHub for manual replacement. No background download or automatic installation.
- Release notes support Vietnamese and English with `<!-- ems:vi -->` / `<!-- ems:en -->` delimiters; older notes retain their original text. The center displays the latest stable release, with history available via GitHub.
- The icon, project files, existing folder names, customer database, layout viewer, eMD bridge and bundled user guides are unchanged. No migration or additional browser runtime.

## v3.5.1 — Modern Help Center
- Redesigned the guide window only: native article view, chapter cards, eMS/eMD selectors, accent-insensitive search, chapter navigation, integrated PDF mode and Save PDF copy.
- Article content is bundled from the same structured source as the PDFs. No browser engine or extra runtime dependencies. Existing application UI, icon, project data and the R05/R01 PDF files are unchanged.

## v3.5.0 — Integrated User Guide
- User Guide now opens a native, offline reader inside eMS at every existing entry point. Select eMS R05 or eMD R01, navigate chapter bookmarks, search PDF text, select a page, fit/zoom/pan, or save a PDF copy.
- The eMD workspace includes its own guide shortcut. Both updated Vietnamese manuals are bundled in the single EXE and portable ZIP; no external PDF viewer or WebEngine runtime is required.
- Existing application palette, icon, settings, project metadata, customer database and BOM archive are unchanged. The old R04 manual remains in source history. Rebuild manuals using `python tools/build_user_guides.py` with ReportLab and DejaVu Sans fonts (not needed at runtime).

## v3.4.0 — eMD Hybrid Workspace
- Select **eMD** in the top module rail, or **eMD BOM** on a selected project.
- Paste your existing eMD HTTPS address and save the connection once. It stays in local eMS preferences, never in the public application source. Open eMD in the configured Windows browser, using the existing site sign-in and browser-local data. The configured indicator is not a network health check.
- Select the destination eMS project, copy its code if needed, and create/export a BOM using the matching code in eMD. Choose the eMD .xlsx export in BOM Bridge. The DMVT/Data format and material rows are validated; mismatched project codes are blocked. Unpriced lines are excluded from the VND reference subtotal. Preview shows up to 500 lines; all valid lines are archived.
- Enter a revision and archive. The complete original XLSX remains byte-for-byte unchanged. A separate SHA-256 receipt records source file, revision, import time, line/group counts, unpriced and missing-code counts, and reference subtotal. Existing revisions and duplicate files are rejected.
- The archive is created **only when importing**, inside the existing electrical BOM folder (`08_ELE/08.07_BOM/eMD` for the guide profile, `06. ELEC/06.03. BOM/eMD` for legacy). Each revision has a separate snapshot directory. No existing files are overwritten. The archived workbook checksum is checked before opening. Review accidental changes or invalid receipts manually.
- Excel import is limited to 32 MiB compressed / 128 MiB expanded and 20,000 rows. No macros are executed; no browser engine, eMD catalog copy, credentials or private website address are shipped. The bridge is a deliberate export/import workflow, not an online database sync or a price-approval system. Archive access is governed by the existing project storage; browser-local eMD records remain in eMD. 
- Existing eMS interface and icon are preserved, including Plant Layout Viewer.

## v3.3.0 — Plant Layout Viewer (pilot)
- Open Customer Workspace, select a Plant, then click **Plant Layout**. Add a layout name, revision, and original PDF file.
- PDF files up to 256 MiB open inside eMS as a read-only in-memory snapshot, without holding the original file open. Refresh reloads the file; larger files can be opened externally. Fit page, fit width, zoom, drag to pan, and select a page. Use Open original to open the source file in Windows.
- Multiple layouts/revisions can be linked to each Plant; the first is current by default and users can explicitly mark another as current. DWG and DXF are linked and open in the installed CAD application; export to PDF for internal preview.
- eMS stores references in the customer master database only, not drawing contents. Paths inside the configured storage root are relative to that root; external paths are absolute. If the source moves or is unavailable, use Edit / relink. Removing a link never deletes a drawing.
- Customer Master Excel export/import includes an optional 09_Plant_Layouts sheet with metadata and paths, not the original files. Access to the original file is still required. Preserve backups of the master database and drawings separately.
- Existing projects, UI, icon and folder templates are unchanged.

## v3.2.2 — Windows icon refresh

The EXE icon now spells eMS explicitly in orange and white on the existing graphite palette, with size-specific icon frames including a pixel-hinted 16px frame. The application UI and workflows are unchanged from v3.2.1. Both Windows EXE packages are checked for the exact embedded icon resources during release.

## v3.2.1 — Original interface + Windows icon

The v3.1.0 application interface (orange/graphite, horizontal modules, customer workspace) has been restored. The new Windows EXE icon is retained in both packages. No project, database, folder or application workflow is changed. Upgrade from v3.2.0 using Storage & updates; portable builds update manually.

## Run locally

Use Python 3.12 on Windows, then run `run.bat` or:
```
python -m pip install -r requirements.txt
python app.py
```
Choose the existing synced OneDrive/NAS folder or a local folder in Storage Settings. eMS never uploads customer data to GitHub. OneDrive/SharePoint synchronizes through the installed client; there is no direct cloud API integration or distributed locking.

## Creating and relinking projects

The wizard previews an explicit folder profile:
- Team guide dated 17 December 2026: 14 top-level folders, 00_COM through 12_Service plus 99_Archive. Workshop and site remain separate. An additive Site Management folder (11.09) is shown in preview; it is a proposed extension to the guide.
- Legacy 1.3: all former folder names, six existing site stages and Site Management 10.06 stay unchanged.

Both profiles work concurrently. Existing projects are discovered from their original project.json; selecting a different storage root or the moved project folder relinks them without migration. Browse Project opens actual folders/files; Open Folder opens the project root. eMS does not automatically repair or rename a tree. Existing documents are never regenerated. New projects are staged before publishing and duplicate project codes are rejected. One local creation lock protects against simultaneous eMS operations on the same filesystem; this is not a distributed sync lock.

Project Info Excel and JSON are created in the chosen profile's COM / Project Info path. Customer Code supports letters, numbers, dash, underscore and dot; Release Code is four digits. Factory and Plant are separate.

## Master Templates

Optional blank Excel and Word forms are generated only for new projects: master timeline, document register, issue register, robot and station cycle time, mechanical and electrical BOM, physical I/O, I/O mapping, I/O test, function test, FAT/SAT, packing list and meeting minutes. Excel tables contain 30 initial rows; cycle-time delta is measured minus target; extend table/formula when adding rows. No imported customer content or company-approved forms are included. Document Register records revision/status/owner/approval/path; eMS does not enforce electronic approval or automatically archive/release documents.

## Site daily report

Select a project and Site Management, select a date and create/edit one consolidated Excel report. The original 10.06 location remains unchanged for legacy projects. The team-guide profile adds 11.09_Site_Management. Site Planning / Daily Report / Punch List remain in the selected site management folder. On edit eMS preserves extra sheets, checks for changes since opening and keeps an earlier workbook in Daily Report/_history. Do not concurrently edit the same report on different synced PCs.

## Build and release

Windows candidate workflow runs tests, GUI smoke test, builds the portable eMS.exe with PyInstaller, runs a packaged smoke test and uploads the EXE plus SHA-256. No release is automatically published. Manual local build: `python -m pip install pyinstaller`, `pyinstaller --noconfirm --onefile --windowed --name eMS app.py`. Test executable on Windows before publishing assets with a stable tag `v2.0.0`. System Update checks published stable GitHub releases and SHA-256; the updater's replacement/rollback still requires real Windows acceptance testing. Keep app binaries outside project storage.

## Test

`python -m unittest discover -s tests -v`
`python app.py --smoke-test`

See RELEASE_CHECKLIST.md for coverage and remaining approval gates.

## Interface language / Ngôn ngữ giao diện

Use the English (EN) / Tiếng Việt (VI) selector in the top header. It switches the application interface immediately and saves the preference in the existing settings file. Project table selection, search, storage, and standard choice are retained. The project wizard, site reports and updater dialogs use the selected language. Folder names, file names, Excel/Word template fields and underlying project/report keys remain canonical English to preserve compatibility; OS error text and native Windows dialogs may use the system language.

## Stable release v2.0.1 and automatic updates

Published stable releases use versioned tags and the exact assets `eMS.exe` and `eMS.exe.sha256`. Existing portable v2.0.0 clients use **System Update** to detect the new stable tag. Future builds can be published by manually running the Windows workflow with `publish_release=true` after incrementing VERSION. The release job only runs after successful unit, packaged application, legacy upgrade and installer rollback tests. The approved v2.0.1 release branch triggers this gate automatically. Do not overwrite a published release tag.

The updated installer checks the staged executable checksum again, waits for the previous process to exit, attempts atomic replacement, retains a uniquely named previous EXE backup, restarts, and logs failures beside the executable. Immediate launch failures attempt rollback; later runtime errors may still require restoring the backup manually. Use a writable local app directory separate from project data. Auto-update is not a distributed sync or project backup mechanism.

## v2.1.0 — Simulation Environment Manager
- In Create Project → Storage & folders, select Simulation Environment Manager, add software/version pairs, review and create.
- Existing Rev.02 guide projects: select the project and click Simulation. Add more environments, open managed folders and open native files using Windows file associations.
- The 19 built-in profiles and custom software create `05_SIM/05.01_<software>/Version_<version>/` with profile-specific sections. Select several versions of one software; repeated folder/versions are rejected. Version suggestions are not verified vendor release lists; type the actual version.
- In newly generated guide projects, fixed `05.01_Process_Simulation` and `05.02_Robot_Simulation` are replaced with selected software folders. Starting with v2.4.4 the new guide sequence is 05.00 inputs, 05.01 selected software, 05.02 cycle-time validation and 05.03 simulation reports. Existing projects are not migrated; their original folders and files remain intact. Legacy v1.3 profile is unchanged.
- This is folder management, not a simulator, vendor project generator or format converter. Native project file creation and compatibility remain the responsibility of the original software. Existing unmanaged folders can be opened through Browse project; no automatic import/migration.
- Folder names are fixed regardless of UI language. New environments contain an environment.json and instructions. In interrupted publication to an existing project, completed folders are retained; review incomplete new folders manually rather than deleting customer files.

## v2.2.0 — Customer Database
- Customer Database sidebar: create/edit/delete site records, search, import Excel (.xlsx, active sheet), CSV (UTF-8), another eMS customer SQLite file, or scan existing eMS projects. CSV template and export are provided.
- Required Customer Code and Customer Name fields; Factory, Plant, Line and Location are optional in the master. Select a complete record in the new-project wizard to populate fields; users may edit the copied values. Customer records are not linked live to old projects.
- Local SQLite file `~/.ems-customers.sqlite3` is separate from the EXE and project storage; back it up while eMS is closed. No customer data is sent to GitHub. Imports are transactional, exact duplicates skip, conflicting data stops the batch for manual review. SQLite import accepts the eMS schema only.
- The regular single-file EXE remains compatible with existing automatic updates. A separately packaged `eMS-portable.zip` uses fixed bundled DLLs instead of extraction into Temp. Extract the entire ZIP into a new folder; portable updates are manual. The same local customer database is used by both editions. The user's reported DLL failure has not been reproduced on CI.

## v2.3.0 — Global Customer Master
- Customer → Factory → Plant → Line → Cell → Station; independent scoped codes, names, location and one main contact per entity. Add children to the selected parent; delete only leaf records. Cascading picker in Create Project populates the fields and records the selected code path without changing project code rules. Project code remains editable; typed locations beyond the selected hierarchy remain allowed.
- Local new database `~/.ems-customer-master.sqlite3` migrates existing v2.2 records on first open, in one transaction. The original `~/.ems-customers.sqlite3` is not modified; back up both files. Legacy names derive suggested codes, collisions receive suffixes, missing intermediate levels become Unspecified; alternate location values are retained in migration notes in the new database. Review generated codes before use. No real customer data is shipped in the public repository.
- Excel workbook: six hierarchy sheets, main contact sheet and read-only project snapshot (current selected project storage). Import hierarchy and contact rows transactionally; conflicting existing records require manual review. Legacy CSV, flat Excel and v2.2 SQLite files can still be imported. No project folders are created by workbook import. Export counts refer to the selected local storage and matching current code path or legacy names, not a live multi-user database. Renaming a code does not change historical project snapshots.
- Customer/Factory/Plant/Line labels and code path are saved into new project metadata; Excel Project Info also includes codes and Cell/Station. Existing projects and Rev.02 tree remain unchanged. One main contact per node, not full CRM.

## v2.3.1 — Offline User Guide
- User Guide / Hướng dẫn buttons in the main sidebar, Customer Database, cascading picker and Create Project open the bundled Vietnamese PDF R01 in the default Windows PDF viewer. The guide documents v2.3.0 features, unchanged in this release.
- Both PyInstaller distributions include the guide. It is copied into a content-addressed subdirectory of `~/.ems-guides` before opening, so closing the app does not remove the document. Changed copies are not overwritten. No Internet connection is needed.
- The guide's examples are illustrative, not preloaded customer data. Existing project folders and master database schema are unchanged. Portable edition still requires manual extraction of future updates; the previously reported one-file DLL issue has not been reproduced or independently resolved.

## v2.4.0 — Factory Workspace
- Customer Database → Factory Workspace: select a parent once; edit only its direct children in a table. Add rows, paste Excel TSV, save a validated batch. Existing records cannot be deleted using the workspace.
- Select a Factory to manage Plants, a Plant to manage Lines, a Line to manage Cells, or a Cell to manage Stations. Factory-specific XLSX includes Factory_Info, Plants, Lines, Cells, Stations and Contacts. Customer/Factory are specified once.
- Import requires a previously registered matching Factory. Identical rows are skipped; differences are rejected atomically; edit existing records in the workspace instead. Existing project snapshots and folder trees remain unchanged.
- Offline Vietnamese guide R02 adds the factory workflow. Portable updates are still manual; the original DLL error on the user's PC remains unverified.

## v2.4.1 — Updater restart hotfix
- Reset PyInstaller's bootloader environment before launching a replacement or rollback EXE, preventing reuse of the deleted onefile temporary extraction directory.
- Older versions do not contain this fix. Close eMS and manually replace eMS.exe once with v2.4.1; subsequently use the in-app updater. Portable updates remain manual.
- Windows CI exercises a real updater handoff from inside the frozen EXE, in addition to clean-shell replacement and rollback. This does not guarantee all PC-specific DLL problems are resolved.

- Updated guide R03: explicit Factory code/name entry, how to save and select the child Factory, Plants and a dedicated factory workbook walkthrough. All guidance buttons open the new bundled file.

## v2.4.2 — Hierarchy clarity and correction
- Master tree shows separate ancestor code columns and full location reference. Add child label adapts to the selected parent; workspace shows required code/name fields with readable widths and reports the incomplete row. Saving one new factory selects it for Plant entry.
- Correct factory / plant level: create the real factory, choose it as destination, check the mistakenly entered sibling factories, review old/new paths and confirm. Descendants shift one level; record IDs, attributes and contacts are retained. Conflicts, stale snapshots and depth overflow are rejected transactionally.
- The correction creates a unique SQLite backup next to the local master database. Existing project metadata and folders are not modified, so historical locations might still point to old codes. No customer data is shipped with the public release.
- Updated offline Vietnamese User Guide R04. Existing updater restart fix retained; portable updates remain manual.


## v2.4.3 — Personal eMS folder standards browser
- Redesigned the read-only standard browser with the personal eMS brand, Navy Blue palette, search, expandable tree, folder details, optional template references and copyable relative paths. EN/VI and the standard picker remain available. Both folder profiles use the actual project creation schema, including dynamic simulation folders and Site Management. No project files or customer database changes.

## v2.4.4 — Simulation numbering correction
- New guide projects now use `05.02_Cycle_Time_Validation` and `05.03_Simulation_Reports`. Standards and wizard previews use the same structure, and the Robot_Cycle_Time.xlsx template is generated in 05.02. Existing projects retain their original paths; adding simulation environments remains non-destructive.

## v2.4.5 — Detailed folder usage guidance

Every folder in both profiles has Vietnamese and English guidance: purpose, documents, phase/owner, expected output and illustrative filename. Select a folder to see its guide immediately, and switch to Subfolders to navigate its children. References to existing eMS templates are shown where applicable. This is a display-only change: project creation paths, numbering, templates and existing project data remain unchanged.

## v2.4.6 — Compact layout folder standard

New guide projects create only four folders under `06_LAYOUT`: `06.00_Input`, `06.01_2D`, `06.02_3D`, `06.03_Release`. Positioning data belongs alongside the 2D/3D design; issued coordinate snapshots and approved/as-built packages go in Release. Folder browser and project wizard share the new schema, with specific bilingual instructions for all four folders. Existing projects and their CAD dependencies are never renamed, relocated or migrated automatically. Legacy v1.3 remains unchanged.

## v2.4.7 — Comprehensive compact mechanical standard

For new guide projects, `07_MEC` follows the design workflow: `07.00_Input`, `07.01_Concept`, `07.02_Calculation`, `07.03_3D`, `07.04_2D`, `07.05_Pneumatic`, `07.06_BOM`, `07.07_Release`. Jig, fixture, gripper and tooling are organized by equipment assembly within 3D/2D to avoid duplicate CAD stores. Pneumatic/hydraulic records, detailed calculation and release/as-built guidance distinguish working files and issued baselines. The optional Mechanical_BOM.xlsx template is created at 07.06_BOM. Existing projects and CAD references are not moved; legacy v1.3 is unchanged.

## v2.4.8 — Common release stages and mechanical CAD environments

LAYOUT, MEC, ELE and PROG use a consistent five-stage Release tree: Preliminary, Review, Approval, Build and AsBuilt. New guide projects create only stage folders, not blank revisions/format trees. Rev and document status are independent of issue purpose; create R00/R01 and optional PDF/DXF/STEP/BOM folders when needed. Newly generated guide Document_Register.xlsx adds Issue Purpose and Package Revision columns with independent status and issue-purpose lists. Build for programming means authorized deployment/commissioning, not automatic permission to download.

The mechanical CAD manager in the new-project wizard and existing-project workspace supports checkbox selection of multiple CAD packages, user-entered version, 2D/3D scope and custom CAD. For example, 07_MEC/07.03_3D/Inventor/CAD_Info.json records software, version and scope, with no version in the directory name. Only selected folders are created; no CAD installations, license checks, conversion or dependency migration are performed. Existing guide projects with recognized older CAD directory names can add new software folders without renaming or overwriting existing data. The legacy profile is unchanged. Native CAD project dependencies must be preserved in the original CAD tool.

This update does not migrate old projects or add missing Release stages to existing directories.

## v2.4.9 — Optional mechanical fluid-power systems

New guide projects use `07.05_Fluid_Power` instead of `07.05_Pneumatic`. Tick Pneumatic, Hydraulic and/or Vacuum in the project wizard; only selected subfolders are created. No selection creates only the parent. Selected systems are recorded in Project Info (when applicable); the wizard previews the actual paths and standards show detailed bilingual guidance for all optional branches. All sizing and calculations remain in 07.02_Calculation; BOM and issued packages remain in their designated groups. Existing projects retain original folders and files; no automatic migration. Legacy v1.3 is unchanged.

## v2.5.0 — Software Library across engineering teams

- Open **Software Library** in the main sidebar. 93 built-in team/destination templates cover SIM, LAYOUT (2D/3D), MEC (2D/3D/fluid power), ELE and PROG (PLC, HMI, robot, SCADA, vision, AGV/AMR). Filter by team or search. Add, edit or remove a template; each has a short folder name, destination, description and nested folder paths. Use a slash for nesting, then preview before saving.
- Export/import reusable JSON to share with colleagues. Imported matching entries are kept unchanged. The library is saved locally next to eMS preferences; it is not a live multi-user sync.
- At new-project creation, **Select project software** opens a single checkbox selector with per-team destination and user-entered version. Selected templates alone are created, without version folders, with a snapshot in `Software_Info.json`. Native file references must be preserved; no software installs or compatibility checks.
- In existing guide projects, select **Project Software** to add new non-conflicting folders. Previous CAD and Simulation managers remain available under **Legacy tools** for older project structures; no automatic migration or renaming. Editing a library template never changes an existing project's folders or metadata.


## v2.5.1 — Compact electrical engineering standard

New guide projects use nine short, consecutively numbered folders under `08_ELE`:
`08.00_Input`, `08.01_Concept`, `08.02_Calculation`, `08.03_Design`, `08.04_IO_Network`, `08.05_Safety`, `08.06_Cable`, `08.07_BOM`, `08.08_Release`.
The Design folder keeps native schematics and panel models together through the existing ELE / Design Software Library target. Its key stays unchanged: old project paths and user-edited library templates remain valid. Physical I/O and network lists are separate from logical mapping in PROG. Safety requirements and assessment records are separate from native circuits and actual test evidence. Issued PDFs, BOM snapshots and native deliverables go in Release, with the existing five issue purposes.
With optional Master Templates, four new blank registers (Power_Load_List, Network_List, Safety_Function_List and Cable_List) are generated in the appropriate folders, alongside the existing Physical_IO_List and Electrical_BOM in their new positions. They are records, not engineering calculation or safety certification tools. No new fixed subfolders except the existing release stages; no changes to legacy v1.3 or existing projects.


## v2.5.2 — Clear software areas

Both Software Library and Project Software use two levels of visible tabs: SIM, LAYOUT, MEC, ELE, PROG; then the relevant software areas. PROG has dedicated PLC, HMI, Robot, SCADA, Vision and AGV/AMR tabs. LAYOUT separates 2D/3D; MEC separates 3D/2D/Fluid Power. Search is scoped to the active area. The selected/total counts in the project picker include hidden selections; switching tabs does not clear checked software or entered versions. The right preview groups all selected entries by team/area with a separate version column, and individual folder trees can be expanded when needed. Existing project software is grouped likewise. Custom templates, software target identifiers, saved metadata and actual project folder paths remain unchanged.


## v2.5.3 — Software Library cards

The Software Library now displays responsive software cards with team-colored monograms, keyboard navigation, scoped search, and a dedicated detail panel showing the folder path, description and expandable folder tree. Add, edit, remove, import, export and refresh are retained. The project software selector keeps its checkbox and version table for efficient multi-selection. Existing catalog entries, template formats, software paths and project data are unchanged.


## v2.5.4 — Dark engineering workspace

- A unified navy dark theme and monochrome navigation icons across the main workspace, folder guidance, software library and dialogs. Overview and Projects are separate pages; Storage and Update are together in one settings page.
- Overview reads real eMS projects: total, confirmed in-progress, upcoming deadlines within 14 days (including today), waiting for handover and overdue open projects. Unknown statuses are not counted as active; completed projects do not appear in open-stage/deadline totals. Stage bars represent the proportion of known open-stage projects.
- The Projects page has searchable project metadata, a status filter, selected-project actions, and an optional tracking editor (stage, status, deadline). The editor writes a separate `eMS_Tracking.json` in the existing Project Info folder only on Save, rejects malformed/stale tracking data, and preserves original project.json, Excel, existing folders and software templates. Existing projects remain untracked until configured.
- Dates shown in the dashboard use the local computer date; deadlines and statuses are manually maintained, not inferred from folders. No demo projects are installed.

## v2.5.5 — Expanded automation software library

- 611 software folder templates (540 distinct tool names), including the original 93 presets and 518 additions across all engineering teams.
- 30 tool types, with a type filter in both the library and project creation picker. Search includes Vietnamese descriptions, folder names, and tool types.
- Broader PLC/PAC, HMI, SCADA, robot, vision, AGV/AMR, motion/drive, safety, network/OPC/IIoT, DCS, MES, simulation, layout, mechanical design, and electrical design catalogs.
- Existing custom libraries receive only new presets, with user definitions taking priority. Once saved, deleted presets stay deleted. Existing project folders are not migrated or changed.
- These are storage templates, including legacy products, suite modules and SDKs, not bundled engineering applications or guaranteed native project formats. Versions remain project-specific metadata in Software_Info.json.

## v2.5.6 — Select project software without a version

- The project software picker now has only a checkbox and software name, with a folder tree preview. A version is no longer required to create or add an environment.
- Version is optional metadata: Software_Info.json stores an empty version and an unspecified status if it is not known. Recorded versions are retained. When adding another area for identical software within the same team and project, an unambiguous recorded version is reused; unrelated tools, teams and projects are not assumed compatible.
- Open Projects, select the project, choose Project Software, and select an existing registered environment to use Update version (optional). A confirmed edit changes the metadata for all registered folders of that same software in the team, preserving the native files, directory names and original project information snapshot. Leave the value blank to mark it unknown. It does not install or detect software versions on the computer.
- Existing templates, 611-entry catalog, library customizations, and project folders are maintained. No bulk migration. Older application versions require nonempty versions and may not list newly created unversioned environments until a version is assigned.


## v2.6.0 — Engineering workspace redesign

Graphite/teal eMS identity, consistent navigation, a persistent project storage bar, and a resizable project list/inspector layout. Existing folder actions, tracking, customer master, software profiles, creating projects, and site reports retain their original behavior and on-disk formats. The overview and project-creation steps have revised presentation, with the existing Vietnamese/English language setting. The updater and data formats remain unchanged; existing project folders are not migrated. Release v2.6.0 is gated on Windows unit, GUI, packaged, and installer upgrade/rollback tests against v2.5.6.


## v2.6.1 — Site Feedback & Technical Study

Under the current team-guide profile, eMS adds `11_SITE/11.09_Site_Management/Site Feedback & Technical Study` with `Evidence`, `Technical Study` and `Lessons Learned`. Existing 11.00–11.09 names and the legacy 10.06 tree are unchanged.

- New projects: the nested folders are always created. If master templates are selected, the blank `Site_Feedback_Register.xlsx` is created as well.
- Existing guide projects: select the project → **Site Management** to add missing folders without moving or deleting originals; click **Create / open feedback register** to create the workbook once or open the existing file in Excel. No project is modified merely by installing the update.
- Onsite logs one unique Feedback ID (e.g. SF-001), date, station, observation, evidence path and any Punch ID. Site Lead/PM assigns discipline, owner and deadline. The engineering team records cause, correction and prevention; verifier records result and closure. Keep evidence/studies in the named folders, link them by ID, and file approved revised designs in their owning discipline folder.
- Statuses: Open, Studying, Action, Verified, Closed. Do not close until verified; record the preventive action or standard update. Use one register on the shared project storage. Excel/OneDrive handles sharing; eMS does not provide real-time collaborative editing, automated notification or approval enforcement.

## v2.7.0 — Site Collaboration

Select a current-standard project → Site Management. Overview reports active, overdue and closed records separately for Punch List and Site Feedback. Use the respective tab to create/edit records, filter by team/status and search IDs, titles, station or owner. New records get project-local PL-001 / SF-001 IDs on save. Select a punch and Create linked feedback to prefill its observation and link its ID; if linked feedback already exists the action opens it. Standalone feedback is also supported.

- Punch: Open → In progress / Blocked → Ready for retest → Closed. Close only with corrective action, verification result and verifier. Site feedback: Open → Studying → Action → Verified → Closed; also requires root cause, prevention and lesson learned at closure. Progress beyond Open requires team, owner and deadline. Reopening a record clears its closure date.
- Attach files from the editor; eMS copies them into the project Evidence area with unique names. Existing attachments remain intact. The linked punch retains its evidence. Use relative references for existing documents or technical studies and record lessons learned in feedback; approved engineering originals stay in their owning discipline.
- The authoritative register is `11_SITE/11.09_Site_Management/eMS_Site_Collaboration.json`, created only after saving a record. Copy it with the project and retain the Evidence folders and _collaboration_history backups. Excel export creates a new two-sheet snapshot, never replaces an existing file. Existing external punch/feedback spreadsheets are preserved, not automatically imported; record existing IDs in Reference or manually transfer them once before the team starts using the workspace.
- Use the same shared project folder; reload before editing. The app detects changed files and serializes writes on a single filesystem, but does not provide a central database, live notifications, permissions, or distributed conflict resolution for separate offline OneDrive copies. Coordinate edits and avoid simultaneous offline edits. The old legacy profile keeps its old Site Management dialog unchanged.

## v3.0.0 — Industrial Orange redesign

Graphite header, industrial orange accents and warm light workspace. The horizontal module navigation replaces the sidebar; all modules, project data, settings and folder profiles are preserved. Site Collaboration remains unchanged in behavior.

## v3.1.0 — Customer Workspace

Customers opens a dedicated main workspace with collapsible hierarchy, selected record details, direct-child navigation, linked project counts, search, and full table view. Import/export remains available through Data tools. The same workspace is available in the customer picker dialog. No database migration or project file changes.
