# eMS — Engineering Master System

Version 1.0.0 MVP for Windows.

Install Python 3.11 or newer, then run `pip install -r requirements.txt` and `python app.py`. Select a local or synced OneDrive folder using Storage Settings. Create Project generates numbered folders, an Excel Project Info workbook and JSON metadata. Factory and Plant are separate fields. Do not create the same project concurrently on multiple synced PCs.

Build an executable with `pip install pyinstaller` and `pyinstaller --onefile --windowed --name eMS app.py`. Output: dist/eMS.exe. No automatic updater yet. Folder structure is provisional. Keep project data outside this repository.
