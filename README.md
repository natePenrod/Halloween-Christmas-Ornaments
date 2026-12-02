Halloween Christmas Ornaments

Halloween ornaments that are also Christmas ornaments.

We didn't get to decorate for Halloween this year, so we're having a crossover holiday with ornaments that look like traditional Christmas ornaments but with Halloween themes. The project currently has two designs: snowflakes made of spider webs, and a Christmas wreath garnished with a famous moth that some of you will hopefully recognize.

This was a quick, fun project built with Claude to test how well it could generate simple artwork and turn it directly into print-ready 3D meshes. I directed the designs, reviewed the output, and test-printed the results on a QIDI X-Max 3. Print settings were deliberately generic (PLA and PETG, a standard 0.4 mm nozzle, 0.2 mm layers) to see whether the models print well without any special tuning.

What it does

<img width="2420" height="1650" alt="catalog_sheet" src="https://github.com/user-attachments/assets/f621f848-93de-4fc5-8c43-4949494dc1bc" />
<img width="1890" height="720" alt="wreath_moth_preview" src="https://github.com/user-attachments/assets/1e807026-dddd-46c8-aa4b-9a3ae70b047a" />

Python scripts that generate each design as STL and SVG files, plus PNG previews, so you can print directly or bring the designs into other workflows (laser cutting, editing, etc.). Everything prints flat with no supports.

Usage

Requires Python 3.10 or newer. Tested with Python 3.12

From the repository root, create a virtual environment and install the dependencies:

python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS / Linux)
pip install -r requirements.txt -e .

Spider-web snowflakes:

cd projects/spider_ornaments
python spider_snowflake.py --out ornament_output

Writes an STL and SVG for each variant, plus a contact sheet comparing them.

Wreath with moth:

cd projects/wreath_moth
python build.py all --out wreath_output

Builds single-colour and two-colour versions. See projects/wreath_moth/README.md for two-colour printing steps.

Notes

Every design is checked for printability before export: a 1.5 mm thick, plastic at least 1.2 mm wide, and cut gaps at least 1.0 mm wide. The wreath build also checks for "floating pieces", thin connections that a slicer would silently drop. That check was added after a test print lost a wing tip this way. The build stops if anything is flagged.

License

MIT
