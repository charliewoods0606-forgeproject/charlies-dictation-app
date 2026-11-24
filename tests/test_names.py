import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dictation.names import fix
from dictation.tidy import polish, quick_clean
T=[(fix,"this is a dick, dick, duds project","this is a DikDikDuds project"),(fix,"the dic dick pieces","the Dikdik pieces"),(fix,"in metrical suggest","in Metricool suggest"),
 (fix,"use Hicksfield's MCP","use Higgsfield's MCP"),(fix,"Cargoes are in","Cargos are in"),(fix,"I want to see dance videos","I want to see dance videos"),(fix,"see dance mini","Seedance mini"),
 (fix,"on tick tock studio","on TikTok studio"),(fix,"the camera moved","the camera moved"),(fix,"symmetrical shapes","symmetrical shapes"),(fix,"tiktok and TikTok","TikTok and TikTok"),
 (quick_clean,"so dick dick duds is good","So DikDikDuds is good"),(polish,"update the The calendar","update the calendar"),(polish,"the fact that When you clicked","the fact that when you clicked"),
 (polish,"flow, but That I'm used","flow, but that I'm used"),(polish,"Good. When you go","Good. When you go"),(polish,"on Google IT support","on Google IT support"),(polish,"it is what it is","it is what it is"),(polish,"I know that that works","I know that that works")]
bad=[(i,f(i),w) for f,i,w in T if f(i)!=w]; print(len(T)-len(bad),"of",len(T),"pass"); [print(b) for b in bad]; sys.exit(bool(bad))
