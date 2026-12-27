# ISH=ishlar/tomN bash vositalar/yigish.sh c009 [p034 ...] - tarjimani qo'llab, rasmlarga joylaydi
cd "$(dirname "$0")/.."; export ISH; mkdir -p "$ISH/natija"
python3 vositalar/qolla.py || exit 1
python3 - "$@" <<'P'
import json,sys,os
ISH=os.environ['ISH']
d=json.load(open(ISH+'/matnlar.json'));ks=[k for k in d if any(f' {c} ' in k or f'- {c}' in k for c in sys.argv[1:])]
for k in range(4): json.dump({n:d[n] for n in ks[k::4]},open(f'{ISH}/m{k}.json','w'))
P
for k in 0 1 2 3; do python3 manga.py birlashtir --qatlam --batafsil --rasmlar "$ISH"/rasmlar --json "$ISH/m$k.json" --natija "$ISH"/natija > "$ISH"/l$k.txt 2>&1 & done; wait
grep -hE 'DIQQAT|CHIQDI|USTMA|Error|Trace' "$ISH"/l?.txt; grep -hc 'joylandi' "$ISH"/l?.txt | paste -sd+ | bc
