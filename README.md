# eMS — Engineering Master System

Version 1.4.0 for Windows.

Install Python 3.11 or newer, then run `pip install -r requirements.txt` and `python app.py`. Select a local or synced OneDrive folder using Storage Settings. Create Project generates numbered folders, an Excel Project Info workbook and JSON metadata. Factory and Plant are separate fields. Do not create the same project concurrently on multiple synced PCs.

Build an executable with `pip install pyinstaller` and `pyinstaller --onefile --windowed --name eMS app.py`. Output: dist/eMS.exe. Use System Update to check for a newer published Windows release. Keep project data outside this repository.


## Site management

Select a project and click **Site Management**. The six implementation steps (Installation, IO Check, Function Test, Trial, Training, SAT) are unchanged. The dialog creates missing `10. SITE/10.06. Site Management` folders for older projects without changing their existing files. New projects receive these folders automatically.

The site manager selects a date and creates or edits one consolidated Excel report per day. Reports are stored in `10.06. Site Management/Daily Report/YYYY-MM-DD_Site_Daily_Report.xlsx`. Record personnel/hours, planned work, progress by stage, issues/support, next day's plan and references to technical records. Keep detailed checks in their original stage folders and use the references field to avoid duplication. Site Planning and Punch List remain document folders accessible from the same dialog.

Avoid concurrent editing of the same report on separate synced PCs. Run the core tests with `python -m unittest discover -s tests -v`.


## Folder standards

The personal eMS folder standard browser shows the same hierarchy used by project creation, with search, expand/collapse, Vietnamese descriptions, selected-folder contents and copyable relative paths. Double-click a child in the contents table to navigate to it. The update does not rename or modify existing project folders.
