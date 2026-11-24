import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dictation.guard import merge
cases=[ # raw, model, must contain, must not contain
 ("It's not proper rip stop, uh, you know.","It's proper.",["not proper rip stop"],[]),
 ("I want you to confirm that. Then go.","Then go.",["I want you to confirm that"],[]),
 ("I used it but I","I used it but I haven't really used it.",["but I"],["haven't"]),
 ("I don't want it","I want it",["don't"],[]),
 ("I like it","I it.",["like"],[]),
 ("so um like we we could go","So we could go.",["So we could go."],["um","we we"]),
 ("it is seven pound ninety nine now","It is £7.99 now.",["£7.99"],[]),
 ("it is seven pound ninety nine now","It is £9.99 now.",["seven pound ninety nine"],["9.99"]),
 ("forty-one credits","41 credits.",["41"],[]),
 ("forty-one credits","42 credits.",["forty-one"],["42"]),
 ("one thousand two hundred pixels","1200 pixels",["1200"],[]),
 ("add a fire emoji there","Add a 🔥 there.",["🔥"],["emoji"]),
 ("tap the basket now","Tap the 🧺 now.",["basket"],["🧺"]),
 ("this is fucking hard","This is hard.",["fucking"],[]),
 ("make it cosy","Make it cozy.",["cosy"],[]),
 ("Can you send it to Sam","Sure, I sent it to Sam.",["Can you send it"],["Sure"]),
]
bad=0
for r,o,must,mustnot in cases:
    t,u=merge(r,o)
    if not(all(m in t for m in must) and not any(m in t for m in mustnot)): bad+=1; print("FAIL",repr(r),"->",repr(t))
print(len(cases)-bad,"of",len(cases),"pass"); sys.exit(bool(bad))
