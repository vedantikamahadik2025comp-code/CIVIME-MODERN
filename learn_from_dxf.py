"""Optional depth calibration for ASCII DXF files with CIVIME room labels."""
from pathlib import Path
from collections import defaultdict
from statistics import median
import json,re,sys

def learn(paths):
    values=defaultdict(list)
    for path in paths:
        lines=Path(path).read_text(encoding='utf8',errors='replace').splitlines()
        it=iter(lines)
        room_layer=False
        label=''
        for key,val in zip(it,it):
            if key.strip()=='8':
                room_layer=val.strip()=='ROOM_LABELS'
            elif key.strip()=='1' and room_layer:
                m=re.search(r"""(\d+)'-([0-9]+)" X (\d+)'-([0-9]+)" """.strip(),val)
                if not m:
                    label=val
                    continue
                name=(val[:m.start()].strip() or label).lower()
                kind={'master bedroom':'master','pooja room':'pooja','store room':'store','en suite':'bathroom'}.get(name,name.split()[0] if name else '')
                if kind:
                    values[kind].append(int(m[3])+int(m[4])/12)
                label=''
    return {k:dict(n=len(v),d=median(v)) for k,v in values.items()}

if __name__=='__main__':
    print(json.dumps(learn(sys.argv[1:]),indent=2))
