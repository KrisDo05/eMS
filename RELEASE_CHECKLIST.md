# Release review — eMS 2.0.0 candidate

## Implementation and validation
- Base: main commit 863dc501 (v1.3.0).
- Compared saved 17 Dec team-tree guide against legacy source; 14 guide roots are preserved verbatim. Older Rev.02 decisions and later legacy site conventions differ. Both profiles are available instead of migrating. Exact later MEC/ELE Input → As Built deep hierarchy and any merged WKS/SITE convention remain unverified; do not claim full Rev.02 compliance. Site Management 11.09 is an explicit proposed extension for new guide projects only, preserving 10.06 for legacy.
- Local core tests: 11 passed on Linux, including original 4 tests. Verify generated Excel tables, formulas, validation, Word files, existing layout and relocation, duplicate/invalid input, staged failure cleanup, settings preservation and stale report handling/history.
- Source compiled without syntax errors. Windows GUI/EXE/upgrade/OneDrive acceptance is required. Candidate CI workflow builds and smoke-tests on Windows; check its result before release.
- Blank templates are original generic forms; approved corporate forms are not automatically imported. Project register is an editable workbook, not an approval/permission engine. No automatic document version promotion, conflict resolution across PCs, native CAD/PLC editing, direct OneDrive/SharePoint API, or ACL management.
- No data migration or modification of existing customer projects during development.

## Release gates
1. Confirm exact final folder profile and optional extension with owner before applying to real new projects.
2. Download candidate EXE and matching SHA-256 from successful Windows workflow; verify checksum.
3. On Windows test create/open/relink, report save/edit, Excel + Word open in Office, path lengths, permissions, unavailable network and sync conflict.
4. Back up a test legacy installation; publish a test release in a controlled environment and validate update/rollback/restart. No public release until approved.
5. Approve generic master forms or replace with authorized company-approved forms. Confirm project data is not stored in app installation directory.

## EN/VI enhancement
- Sidebar selector changes the live UI and retains the setting between launches. No project metadata, workbook content or folder paths are translated or renamed.
- Added four localization unit tests and expanded Windows source/packaged smoke tests to exercise both languages, selection preservation, persistence, wizard and site dialogs.
- Native Windows dialog language follows system settings; exported template field names remain stable English.

## v2.0.1 release authorization
- The owner approved a stable GitHub release so the v2.0.0 updater can discover it.
- Added 5 updater unit tests and a Windows integration gate using the previous artifact, exact legacy install script, enhanced atomic installer and failed-start rollback. No stable publish until the gate succeeds.
- Real client network/storage/permissions and long-running application behavior remain subject to acceptance.

## v2.1.0 — Simulation Environment Manager
- User authorized 19 software profiles, editable version options, dynamic 05.01 and omission of 05.02 for newly created Rev.02 guide projects.
- 28 local unit tests passed, including all 19 profiles, multiple versions, custom name, rejection of invalid/duplicate paths, old 05.01/05.02 data preservation, legacy unchanged, read-only discovery and staging failure.
- Windows source/packaged GUI smoke and installer integration required before stable publishing. Exact vendor versions, native application launches and live OneDrive/storage acceptance are not verified.

## v2.2.0 — Customer Database
- 36 local unit tests passed; eight additional tests cover persistence, multiple sites, import/export, conflicts, stale edit/delete and existing project data preservation.
- Windows CI checks both EXE and portable smoke tests, previous EXE update and rollback. Real user PC and the original DLL error still require acceptance. Portable ZIP does not use automatic replacement.

## v2.3.0 — Global Customer Master
- 44 unit tests passed locally, including hierarchical codes, parent constraints, legacy migration preserving original database bytes, Excel roundtrip, scoped contacts, transactional conflict handling and original project code preservation. Windows CI validates cascading picker, both Windows builds and updater/rollback.
- Production customer names and IDs are not preloaded into public repo; local import required. Real PC acceptance and migration of actual user records remain unverified.

## v2.3.1 — Offline User Guide
- 47 local unit tests passed, including PDF copy, reuse, invalid document and no overwrite. GUI smoke clicks all four guide buttons using a recording launcher; packaged smoke verifies the bundled PDF is present and matches the persistent copy.
- The user's actual default Windows PDF viewer and original DLL issue remain subject to acceptance.

## v2.4.0 — Factory Workspace
- 53 local unit tests passed, including scoped batch edits, stale/duplicate protection, no deletion, factory-specific Excel roundtrip, cross-factory rejection and transactional rollback.
- Windows source and both packaged smoke tests exercise the scoped workspace and bundled guide R02; stable publication requires successful Windows workflow gates.
- Factory XLSX adds missing records only; conflicting rows require workspace edits. Existing project snapshots, Rev.02 and database schema unchanged. Portable updates remain manual and user PC acceptance is pending.

## v2.4.1 — Update restart fix
- 54 unit tests including restart environment isolation. Windows CI tests actual frozen EXE invoking its installer and relaunching a fresh frozen process, plus checksum and rollback.
- Old updater cannot retroactively receive this fix: manual one-time replacement recommended. No changes to user master data or project files. User PC acceptance remains pending.

- Frozen handoff detected PowerShell module discovery issue; the revised installer launches the system Windows PowerShell with fresh module lookup and DLL search environment. Guide R03 included.

## v2.4.2 — Customer hierarchy correction
- 60 unit tests including six new tests for conversion, snapshot/backup, collisions, cross-customer protection, stale data and depth limit.
- Windows source and both packaged smoke tests exercise code columns, reference, recovery preview and actual transaction; stable release gated by build, updater/rollback and packaged smoke.
- Real user database not accessed; correction requires explicit local selection and confirmation. Existing project files unchanged; old location references remain historical.
