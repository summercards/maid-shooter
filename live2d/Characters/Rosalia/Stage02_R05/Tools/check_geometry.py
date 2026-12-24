"""Run the earlier skirt and depth regression on all revised surfaces."""
from pathlib import Path
file=Path(__file__).resolve().parents[2]/'Stage02_R04/Tools/check_geometry.py'
code=file.read_text().replace('len(obs)==63','len(obs)==72')
exec(compile(code,str(file),'exec'),{'__file__':__file__,'__name__':'__main__'})
