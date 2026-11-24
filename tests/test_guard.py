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
from dictation.restarts import clean
rbad=0
for r,want in [("his is a f his is faceless sport edits","his is faceless sport edits"),("they're th they're not","they're not"),
  ("we could we could go","we could go"),("no no no stop","no no no stop"),("very very good","very very good"),
  ("I don't know, I don't know","I don't know"),("day to day","day to day"),("the more the merrier","the more the merrier"),
  ("pick option b because it is best","pick option b because it is best"),("I had had enough","I had had enough"),
  ("to be or not to be","to be or not to be"),("I don't I don't want it","I don't want it"),("um so uh yes","so yes"),
  ("twenty twenty vision is 20 20","twenty twenty vision is 20 20"),("He said that. He said that.","He said that. He said that."),
  ("can you do it, do it now","can you do it now"),("I like it","I like it"),("it looks like AI","it looks like AI"),("Like, look at it","Look at it"),("with like the leaf","with the leaf"),("something like that","something like that"),("I quite like the Apple style","I quite like the Apple style"),("do it like this","do it like this"),("would you like one","would you like one"),("some something","some something"),("in into the box","in into the box")]:
    g=clean(r); cases.append((r,r,[],[])); 
    if g!=want: rbad+=1; print("RESTART",repr(r),"->",repr(g))
bad=rbad
for r,o,must,mustnot in cases:
    t,u=merge(r,o)
    if not(all(m in t for m in must) and not any(m in t for m in mustnot)): bad+=1; print("FAIL",repr(r),"->",repr(t))
print(len(cases)-bad,"of",len(cases),"pass"); sys.exit(bool(bad))
