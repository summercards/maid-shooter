"""Curves in the local, registered hair drawing. Each path lists seven joints for six bones."""
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'Art'
OLD=ROOT.parent/'Stage02_R04'
CHECKS=ROOT/'Review/Checks'
CANDIDATES=ART/'Candidates'
NAMES=('Air','Thread','Core','Wave','Spiral')
LABELS={'Air':'上层飞发','Thread':'远端细卷','Core':'底层长发','Wave':'主波浪','Spiral':'近侧卷发'}
PATHS={
    'L':{
        'Air':[(360,96),(310,108),(265,96),(219,74),(181,117),(142,98),(86,135)],
        'Thread':[(360,96),(307,116),(245,142),(190,154),(128,126),(65,144),(30,194)],
        'Core':[(360,96),(343,139),(307,169),(263,175),(224,187),(189,186),(144,191)],
        'Wave':[(360,96),(314,112),(260,134),(215,153),(162,136),(107,139),(98,192)],
        'Spiral':[(360,96),(331,124),(290,143),(248,145),(214,178),(177,196),(139,215)]
    },
    'B':{
        'Air':[(266,83),(230,86),(190,76),(155,53),(126,58),(111,86),(73,68)],
        'Thread':[(266,83),(229,107),(187,90),(142,78),(98,92),(65,115),(38,143)],
        'Core':[(266,83),(243,108),(213,125),(180,134),(151,140),(126,139),(106,157)],
        'Wave':[(266,83),(222,108),(177,113),(137,105),(100,123),(106,166),(72,196)],
        'Spiral':[(266,83),(244,103),(212,112),(185,101),(152,117),(155,149),(140,178)]
    },
    'R':{
        'Air':[(24,52),(62,49),(99,62),(137,74),(167,55),(206,50),(218,78)],
        'Thread':[(24,52),(76,89),(126,100),(176,123),(231,158),(281,152),(307,191)],
        'Core':[(24,52),(47,94),(87,115),(131,110),(168,90),(197,93),(213,116)],
        'Wave':[(24,52),(66,91),(120,112),(176,124),(214,106),(248,121),(241,188)],
        'Spiral':[(24,52),(39,99),(60,141),(96,123),(126,117),(145,133),(135,163)]
    }
}
def box(view):
    return json.loads((CANDIDATES/f'{view}_request.json').read_text())['registered_crop']

def chain(view,lock):
    return [f'{view}.Lock.{lock}.{index:02}' for index in range(1,7)]

def key(view,lock):
    return f'{view}_Hair.{lock}'

def save_json(file,data):
    file.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')

