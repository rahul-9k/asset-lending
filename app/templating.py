from pathlib import Path
from fastapi.templating import Jinja2Templates

# One shared template loader, so every route finds the same templates folder.
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))